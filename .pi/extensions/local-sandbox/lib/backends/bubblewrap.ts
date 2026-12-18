/**
 * Linux backend: bubblewrap (`bwrap`), the unprivileged sandbox used by Flatpak.
 *
 * Filesystem policy maps onto bind mounts:
 *   - the whole host is mounted read-only (`--ro-bind / /`);
 *   - `allowWrite` entries (and the temp dir) are re-bound read-write;
 *   - `denyWrite` entries are re-bound read-only. A path that does not exist yet
 *     is pinned with a read-only `/dev/null`, which makes bwrap create an empty
 *     placeholder on the host; it is removed again when the command exits.
 *   - `denyRead` directories are replaced with an empty tmpfs; files are hidden
 *     behind `/dev/null`.
 *   - guard paths (policy files, profiles, extension source) are read-only.
 *
 * Network policy uses a network namespace:
 *   - `deny`  : `--unshare-net` (no interfaces except loopback);
 *   - `allow` : host network namespace;
 *   - `proxy` : `--unshare-net` plus a small Node relay that listens on the
 *               namespace's loopback and forwards to the approval proxy's Unix
 *               socket. HTTP(S) clients see `*_PROXY=http://127.0.0.1:<port>`.
 *
 * Bubblewrap brings loopback up inside a new network namespace, which is what
 * makes the per-destination proxy work without extra privileges.
 */

import { spawnSync } from "node:child_process";
import { existsSync, lstatSync, mkdirSync, rmSync, statSync } from "node:fs";
import { dirname, isAbsolute, join } from "node:path";
import { fileURLToPath } from "node:url";
import { errorCode, expand, hasGlob, literalPaths, pruneSessionFiles, realPath, whichSync } from "../policy.ts";
import type {
	KernelNetwork,
	PrepareResult,
	SandboxBackend,
	SandboxPolicy,
	WrapRequest,
	WrapResult,
} from "./types.ts";

const RELAY_SCRIPT = fileURLToPath(new URL("../linux-netns-relay.mjs", import.meta.url));

interface MountArgs {
	args: string[];
	/** Empty placeholder files bwrap will create for missing denyWrite paths. */
	placeholders: string[];
}

export class BubblewrapBackend implements SandboxBackend {
	readonly id = "bubblewrap" as const;
	readonly label = "Linux bubblewrap";
	readonly capabilities = { filesystem: true, network: true, portFilter: false, proxy: true };
	readonly supported = process.platform === "linux";

	private bwrap: string | null = null;
	private policy: SandboxPolicy | undefined;

	prepare(policy: SandboxPolicy, networks: KernelNetwork[]): PrepareResult {
		const warnings: string[] = [];
		const available = new Set<KernelNetwork>();
		this.bwrap = null;
		this.policy = policy;

		if (!this.supported) {
			warnings.push("bubblewrap is only used on Linux");
			return { ok: false, warnings, available };
		}

		const bwrap = whichSync("bwrap");
		if (!bwrap) {
			warnings.push("bubblewrap (bwrap) not found on PATH — install it to arm the OS-level layer on Linux");
			return { ok: false, warnings, available };
		}

		const probe = spawnSync(
			bwrap,
			[
				"--die-with-parent",
				"--new-session",
				"--unshare-pid",
				"--unshare-net",
				"--ro-bind",
				"/",
				"/",
				"--dev",
				"/dev",
				"--proc",
				"/proc",
				"--",
				"/bin/sh",
				"-c",
				"true",
			],
			{ timeout: 5000, encoding: "utf8" },
		);
		if (probe.error || probe.status !== 0) {
			const detail = (probe.error?.message || probe.stderr || `exit ${probe.status}`).trim();
			warnings.push(`bubblewrap probe failed (${detail})`);
			return { ok: false, warnings, available };
		}

		try {
			mkdirSync(policy.profileDir, { recursive: true, mode: 0o700 });
			pruneSessionFiles(policy.profileDir);
		} catch {
			// The directory is only used for guard paths and the proxy socket; bwrap itself is fine.
		}

		this.bwrap = bwrap;
		available.add("allow");
		available.add("deny");
		if (existsSync(RELAY_SCRIPT)) available.add("proxy");
		else warnings.push("network.mode=proxy is unavailable on Linux: the network relay script is missing");

		return { ok: available.size > 0, warnings, available };
	}

	wrap(request: WrapRequest): WrapResult {
		const bwrap = this.bwrap;
		const policy = this.policy;
		if (!bwrap || !policy) throw new Error("local-sandbox: bubblewrap is not prepared");

		const shell = isAbsolute(request.shell) ? request.shell : (whichSync(request.shell) ?? "/bin/bash");
		const mounts = this.buildMounts(policy);

		const args = ["--die-with-parent", "--new-session"];
		if (request.network !== "allow") args.push("--unshare-net");
		args.push(...mounts.args, "--unshare-pid", "--proc", "/proc");

		if (request.network === "proxy") {
			const socket = request.proxy?.unixSocketPath;
			if (!socket) throw new Error("local-sandbox: proxy mode on Linux needs the local proxy's Unix socket");
			args.push("--", process.execPath, RELAY_SCRIPT, socket, shell, "-c", request.command);
		} else {
			args.push("--", shell, "-c", request.command);
		}

		return { bin: bwrap, args, cleanup: this.placeholderCleanup(mounts.placeholders) };
	}

	dispose(): void {
		this.bwrap = null;
		this.policy = undefined;
	}

	/** Bind mounts, in application order: writable first, then every deny/guard mask. */
	private buildMounts(policy: SandboxPolicy): MountArgs {
		const mountBase = policy.allowWriteAll
			? (["--bind", "/", "/"] as const)
			: (["--ro-bind", "/", "/"] as const);
		const args: string[] = [...mountBase, "--dev", "/dev"];
		const placeholders: string[] = [];

		if (!policy.allowWriteAll) {
			const tmp = realPath(policy.tmpdir);
			if (existsSync(tmp)) args.push("--bind-try", tmp, tmp);
			for (const raw of policy.allowWrite) {
				if (hasGlob(raw)) continue;
				const target = realPath(expand(raw, policy.cwd));
				if (!existsSync(target)) {
					try {
						mkdirSync(target, { recursive: true, mode: 0o700 });
					} catch (error) {
						// Possibly a file path, or not ours to create; the write itself will fail.
						if (errorCode(error) !== "EEXIST") continue;
					}
				}
				args.push("--bind-try", target, target);
			}
		}

		// denyWrite wins over allowWrite: applied after the writable binds.
		for (const p of literalPaths(policy.denyWrite, policy.cwd)) {
			if (existsSync(p)) args.push("--ro-bind-try", p, p);
			else if (existsSync(dirname(p))) {
				// bwrap creates an empty mount point on the host; cleanup removes it again.
				args.push("--ro-bind", "/dev/null", p);
				placeholders.push(p);
			}
		}

		// denyRead: an empty tmpfs hides a directory (and stays ephemeral), /dev/null hides a file.
		for (const p of literalPaths(policy.denyRead, policy.cwd)) {
			let isDirectory = false;
			try {
				isDirectory = statSync(p).isDirectory();
			} catch {
				continue;
			}
			if (isDirectory) args.push("--tmpfs", p);
			else args.push("--ro-bind", "/dev/null", p);
		}

		// Self-protection, last so it wins over any allowWrite that covers these paths.
		for (const p of [...policy.guardPaths, join(policy.agentDir, "extensions")])
			if (existsSync(p)) args.push("--ro-bind-try", p, p);

		return { args, placeholders };
	}

	private placeholderCleanup(placeholders: string[]): (() => void) | undefined {
		if (placeholders.length === 0) return undefined;
		return () => {
			for (const p of placeholders) {
				try {
					const stat = lstatSync(p);
					// Only remove the empty placeholder bwrap made, never a file that gained content.
					if (stat.isFile() && stat.size === 0) rmSync(p, { force: true });
				} catch {
					// Already gone.
				}
			}
		};
	}
}
