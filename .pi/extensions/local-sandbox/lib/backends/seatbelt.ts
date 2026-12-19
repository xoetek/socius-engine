/**
 * macOS backend: Apple's built-in Seatbelt (`/usr/bin/sandbox-exec`).
 *
 * One SBPL profile file per process + cwd (+ network variant) is written to
 * `<agentDir>/sandbox/`, then validated by actually applying it to `/usr/bin/true`.
 * Concurrent pi sessions and subagents therefore never overwrite each other's policy.
 *
 * This is a straight port of the original macOS-only implementation; the
 * generated profile text is unchanged.
 */

import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { proxyEnvironment } from "../local-sandbox-proxy.ts";
import { errorCode, expand, hasGlob, pruneSessionFiles, realPath, sessionPath } from "../policy.ts";
import type {
	KernelNetwork,
	PrepareResult,
	SandboxBackend,
	SandboxPolicy,
	WrapRequest,
	WrapResult,
} from "./types.ts";

const SANDBOX_EXEC = "/usr/bin/sandbox-exec";
/** Pre-fix single shared file; no longer written, warned about if still present. */
const LEGACY_PROFILE_NAME = "local-sandbox-profile.sb";

/** Devices that toolchains need; always writable, even outside allowWrite. */
const ALWAYS_WRITE = ["/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", "/dev/tty", "/dev/dtracehelper"];

/** Emit both forms: the path may be a file, a directory, or not exist yet. */
function sbplNode(p: string): string[] {
	const real = realPath(p);
	return [`(literal ${JSON.stringify(real)})`, `(subpath ${JSON.stringify(real)})`];
}

export function buildSeatbeltProfile(policy: SandboxPolicy, network: "allow" | "deny" | "proxy"): string {
	const lines: string[] = [
		"(version 1)",
		"(deny default)",
		"(allow process-exec*)",
		"(allow process-fork)",
		"(allow signal)",
		"(allow system*)",
		"(allow sysctl-read)",
		"(allow mach-lookup)",
		"(allow file-map-executable)",
		"(allow file-ioctl)",
		"(allow ipc-posix-shm)",
		"(allow file-read*)",
	];
	// Glob patterns cannot be expressed reliably in Seatbelt; they are enforced by the tool layer.
	for (const p of policy.denyRead)
		if (!hasGlob(p)) for (const node of sbplNode(expand(p, policy.cwd))) lines.push(`(deny file-read* ${node})`);

	if (policy.allowWriteAll) lines.push("(allow file-write*)");
	else {
		lines.push("(deny file-write*)");
		for (const device of ALWAYS_WRITE) lines.push(`(allow file-write* (literal ${JSON.stringify(device)}))`);
		lines.push(`(allow file-write* (subpath ${JSON.stringify(realPath(policy.tmpdir))}))`);
		for (const p of policy.allowWrite)
			lines.push(`(allow file-write* (subpath ${JSON.stringify(realPath(expand(p, policy.cwd)))}))`);
	}
	for (const p of policy.denyWrite)
		if (!hasGlob(p)) for (const node of sbplNode(expand(p, policy.cwd))) lines.push(`(deny file-write* ${node})`);

	if (network === "deny") lines.push("(deny network*)");
	else if (network === "proxy") {
		// Only the proxy port and the explicit loopback allowlist are reachable. The proxy runs in
		// pi's process, outside this profile, and enforces per-connection approval.
		lines.push("(deny network*)");
		for (const port of new Set(policy.allowLoopbackPorts)) {
			if (Number.isInteger(port) && port > 0 && port <= 65535) {
				lines.push(`(allow network-outbound (remote tcp "localhost:${port}"))`);
			}
		}
		// Unix-domain sockets are matched by exact path (no wildcard, no allow-all):
		// Seatbelt treats a Unix-socket connect() as network-outbound too.
		const seenSockets = new Set<string>();
		for (const p of policy.allowUnixSockets) {
			if (!p.trim()) continue;
			const socket = realPath(expand(p, policy.cwd));
			if (seenSockets.has(socket)) continue;
			seenSockets.add(socket);
			lines.push(`(allow network-outbound (remote unix-socket (path-literal ${JSON.stringify(socket)})))`);
		}
	} else {
		lines.push("(allow network*)");
		// Seatbelt network addresses only accept "*" or "localhost" as the host, so
		// arbitrary domains/IPs cannot be filtered here. Ports are supported.
		for (const port of policy.denyPorts) {
			lines.push(`(deny network-outbound (remote tcp "*:${port}"))`);
			lines.push(`(deny network-outbound (remote udp "*:${port}"))`);
		}
	}
	// Self-protection, emitted last so these denials win over any allowWrite that covers them.
	// The extensions directory is kernel-only: pi's own write/edit tools stay able to maintain
	// extension source, which is loaded at startup rather than at command time.
	for (const p of [...policy.guardPaths, join(policy.agentDir, "extensions")])
		for (const node of sbplNode(p)) lines.push(`(deny file-write* ${node})`);
	return `${lines.join("\n")}\n`;
}

/** Validate the profile by actually applying it. Catches syntax errors and sandboxed-pi. */
function profileApplies(file: string): string | null {
	const probe = spawnSync(SANDBOX_EXEC, ["-f", file, "/usr/bin/true"], { timeout: 5000, encoding: "utf8" });
	if (probe.error || probe.status !== 0) return (probe.error?.message || probe.stderr || `exit ${probe.status}`).trim();
	return null;
}

export class SeatbeltBackend implements SandboxBackend {
	readonly id = "seatbelt" as const;
	readonly label = "macOS Seatbelt";
	readonly capabilities = { filesystem: true, network: true, portFilter: true, proxy: true };
	readonly supported = process.platform === "darwin";

	private profiles = new Map<KernelNetwork, string>();

	prepare(policy: SandboxPolicy, networks: KernelNetwork[]): PrepareResult {
		const warnings: string[] = [];
		const available = new Set<KernelNetwork>();
		this.profiles.clear();

		if (!this.supported || !existsSync(SANDBOX_EXEC)) {
			warnings.push(`${SANDBOX_EXEC} not found — macOS Seatbelt is unavailable`);
			return { ok: false, warnings, available };
		}

		try {
			mkdirSync(policy.profileDir, { recursive: true, mode: 0o700 });
			pruneSessionFiles(policy.profileDir);
		} catch (error) {
			warnings.push(`Seatbelt profile directory unavailable (${errorCode(error)}); cannot write a policy file`);
			return { ok: false, warnings, available };
		}

		// Backends that need several variants (ask/proxy) use a suffix per variant;
		// a single-variant session keeps the original unsuffixed file name.
		const suffixed = networks.length > 1;
		const profilePaths: Partial<Record<KernelNetwork, string>> = {};
		for (const network of new Set(networks)) {
			const file = sessionPath(policy.profileDir, policy.cwd, suffixed ? `-${network}` : "", ".sb");
			try {
				writeFileSync(file, buildSeatbeltProfile(policy, network), { mode: 0o600 });
			} catch (error) {
				// Usual cause: this pi process is itself inside a foreign Seatbelt profile — a pi
				// launched from a sandboxed bash command — so it cannot write its own profile.
				warnings.push(`Seatbelt ${network} profile unwritable (${errorCode(error)})`);
				continue;
			}
			const problem = profileApplies(file);
			if (problem) {
				warnings.push(`Seatbelt ${network} profile did not apply (${problem})`);
				continue;
			}
			this.profiles.set(network, file);
			profilePaths[network] = file;
			available.add(network);
		}

		const legacy = join(policy.agentDir, LEGACY_PROFILE_NAME);
		if (existsSync(legacy))
			warnings.push(`legacy shared profile still present: ${legacy} — delete it after restarting all pi sessions`);

		return { ok: available.size > 0, warnings, available, profilePaths };
	}

	wrap(request: WrapRequest): WrapResult {
		const profile = this.profiles.get(request.network);
		if (!profile) throw new Error(`local-sandbox: no Seatbelt profile for network mode ${request.network}`);
		return {
			bin: SANDBOX_EXEC,
			args: ["-f", profile, request.shell, "-c", request.command],
			env:
				request.network === "proxy" && request.proxy ? proxyEnvironment(request.proxy.url) : undefined,
		};
	}

	dispose(): void {
		this.profiles.clear();
	}
}
