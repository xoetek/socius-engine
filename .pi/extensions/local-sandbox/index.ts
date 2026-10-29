/**
 * local-sandbox — zero-download OS-level sandboxing for pi (macOS)
 *
 * Uses only Node built-ins + Apple's built-in /usr/bin/sandbox-exec.
 * No npm install, no Docker, no VM, nothing downloaded.
 *
 * Two enforcement layers:
 *  1. The `bash` tool and your `!` commands run inside a macOS Seatbelt
 *     profile: file writes restricted to allowWrite, sensitive paths
 *     unreadable, network optionally blocked or port-restricted. One profile file per process +
 *     cwd (<agentDir>/sandbox/pi-sandbox-<pid>-<hash>.sb), so concurrent pi
 *     sessions and subagents cannot overwrite each other's policy.
 *  2. `read` / `write` / `edit` / `grep` / `find` / `ls` do not go through a
 *     shell, so their paths are checked against the same policy and blocked.
 *
 * Self-protection (not configurable): the generated profile, both policy files,
 * and the extensions directory are write-denied inside the sandbox, so a
 * sandboxed command cannot rewrite the rules it is about to obey.
 *
 * Config (merged; project wins over global; project found by walking up):
 *   ~/.pi/agent/extensions/local-sandbox.json
 *   <project>/.pi/local-sandbox.json
 *
 * Network modes:
 *   allow — shell network allowed (denyPorts still applies)
 *   deny  — all shell network blocked
 *   ask   — prompt before each agent bash command; subagents tunnel the prompt
 *           to the parent UI over PI_SANDBOX_APPROVAL_SOCKET
 *   proxy — sandbox can only reach a local HTTP/HTTPS proxy; the proxy asks
 *           per destination (and enforces denyDomains/denyPorts). Subagents
 *           run their own proxy and tunnel approvals to the parent UI.
 *
 * Usage:
 *   pi                 # sandbox on (when enabled in config)
 *   pi --no-sandbox    # off
 *   /sandbox           # show active policy
 *   /sandbox test      # self-test the real profile
 */

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import * as net from "node:net";
import { homedir } from "node:os";
import { dirname, join, resolve as resolvePath } from "node:path";
import type { BashOperations, ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { createBashToolDefinition, getAgentDir } from "@earendil-works/pi-coding-agent";
import { startNetworkProxy, type NetworkProxy } from "./lib/local-sandbox-proxy.ts";

const CONFIG_NAME = "local-sandbox.json";
const SANDBOX_EXEC = "/usr/bin/sandbox-exec";
/** Profiles live here, one per process+cwd, so concurrent pi sessions cannot clobber each other. */
const PROFILE_DIR_NAME = "sandbox";
/** Pre-fix single shared file; no longer written, warned about if still present. */
const LEGACY_PROFILE_NAME = "local-sandbox-profile.sb";

type NetworkMode = "allow" | "deny" | "ask" | "proxy";

interface Config {
	enabled: boolean;
	network: { mode?: NetworkMode; offline: boolean; denyDomains: string[]; allowDomains: string[]; denyPorts: number[] };
	filesystem: { denyRead: string[]; allowWrite: string[]; denyWrite: string[]; allowWriteAll: boolean };
	envDeny: string[];
	notify: boolean;
}

function networkModeOf(cfg: Config): NetworkMode {
	return cfg.network.mode ?? (cfg.network.offline ? "deny" : "allow");
}

const DEFAULTS: Config = {
	enabled: true,
	network: { offline: false, denyDomains: [], allowDomains: [], denyPorts: [] },
	filesystem: {
		denyRead: ["~/.ssh", "~/.aws", "~/.gnupg", "~/.config/gcloud"],
		allowWrite: [".", "/tmp", "~/.pi/agent"],
		denyWrite: [".env", ".env.*", "*.pem", "*.key", "~/.pi/agent/auth.json"],
		allowWriteAll: false,
	},
	envDeny: [],
	notify: true,
};

const expand = (p: string, cwd: string) =>
	p === "~" ? homedir() : p.startsWith("~/") ? join(homedir(), p.slice(2)) : resolvePath(cwd, p);

/** Seatbelt matches real paths, so resolve symlinks (/tmp -> /private/tmp). */
function realPath(p: string): string {
	try {
		return realpathSync(p);
	} catch {
		const dir = realPath(join(p, ".."));
		return join(dir, p.split("/").pop()!);
	}
}

/** Emit both forms: the path may be a file, a directory, or not exist yet. */
function sbplNode(p: string): string[] {
	const real = realPath(p);
	return [`(literal ${JSON.stringify(real)})`, `(subpath ${JSON.stringify(real)})`];
}

const hasGlob = (p: string) => p.includes("*") || p.includes("?");

const globToRegExp = (g: string) =>
	new RegExp(`^${g.replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, ".")}$`);

function matches(p: string, patterns: string[], cwd: string): boolean {
	return patterns.some((raw) => {
		const full = expand(raw, cwd);
		if (raw.includes("*") || raw.includes("?")) return globToRegExp(full).test(p) || globToRegExp(raw).test(p);
		return p === full || p.startsWith(full.endsWith("/") ? full : `${full}/`);
	});
}

/** Same as matches(), but resolves symlinks on both sides (/tmp vs /private/tmp). */
function matchesReal(p: string, patterns: string[], cwd: string): boolean {
	return matches(p, patterns.map((raw) => (hasGlob(raw) ? raw : realPath(expand(raw, cwd)))), cwd);
}

function stringList(value: unknown): string[] | undefined {
	if (!Array.isArray(value)) return undefined;
	return value.filter((item): item is string => typeof item === "string").map((item) => item.trim()).filter(Boolean);
}

function portList(value: unknown): number[] | undefined {
	if (!Array.isArray(value)) return undefined;
	return value
		.map((item) => Number(item))
		.filter((port) => Number.isInteger(port) && port > 0 && port <= 65535);
}

/** Nearest project policy, walking up like .gitignore / AGENTS.md discovery. */
function findProjectConfig(cwd: string): string | null {
	let current = resolvePath(cwd);
	while (true) {
		const candidate = join(current, ".pi", CONFIG_NAME);
		if (existsSync(candidate)) return candidate;
		const parent = dirname(current);
		if (parent === current) return null;
		current = parent;
	}
}

function loadConfig(cwd: string): { cfg: Config; projectConfigPath: string | null } {
	const cfg: Config = JSON.parse(JSON.stringify(DEFAULTS));
	const projectConfigPath = findProjectConfig(cwd);
	for (const p of [join(getAgentDir(), "extensions", CONFIG_NAME), projectConfigPath]) {
		if (!p || !existsSync(p)) continue;
		try {
			const o = JSON.parse(readFileSync(p, "utf8")) as {
				enabled?: unknown;
				network?: { mode?: unknown; offline?: unknown; denyDomains?: unknown; allowDomains?: unknown; denyPorts?: unknown };
				filesystem?: Record<string, unknown>;
				envDeny?: unknown;
				notify?: unknown;
			};
			if (typeof o.enabled === "boolean") cfg.enabled = o.enabled;
			if (o.network && typeof o.network === "object") {
				if (
					o.network.mode === "allow" ||
					o.network.mode === "deny" ||
					o.network.mode === "ask" ||
					o.network.mode === "proxy"
				) {
					cfg.network.mode = o.network.mode;
				}
				if (typeof o.network.offline === "boolean") cfg.network.offline = o.network.offline;
				cfg.network.denyDomains = stringList(o.network.denyDomains) ?? cfg.network.denyDomains;
				cfg.network.allowDomains = stringList(o.network.allowDomains) ?? cfg.network.allowDomains;
				cfg.network.denyPorts = portList(o.network.denyPorts) ?? cfg.network.denyPorts;
			}
			if (o.filesystem && typeof o.filesystem === "object") {
				const denyRead = stringList(o.filesystem.denyRead);
				const allowWrite = stringList(o.filesystem.allowWrite);
				const denyWrite = stringList(o.filesystem.denyWrite);
				if (denyRead) cfg.filesystem.denyRead = denyRead;
				if (allowWrite) cfg.filesystem.allowWrite = allowWrite;
				if (denyWrite) cfg.filesystem.denyWrite = denyWrite;
				if (typeof o.filesystem.allowWriteAll === "boolean") cfg.filesystem.allowWriteAll = o.filesystem.allowWriteAll;
			}
			if (Array.isArray(o.envDeny)) cfg.envDeny = stringList(o.envDeny) ?? cfg.envDeny;
			if (typeof o.notify === "boolean") cfg.notify = o.notify;
		} catch (e) {
			console.error(`local-sandbox: could not parse ${p}: ${e}`);
		}
	}
	return { cfg, projectConfigPath };
}

/** Devices and per-user temp dir that toolchains need; always writable, even outside allowWrite. */
const ALWAYS_WRITE = [
	"/dev/null",
	"/dev/zero",
	"/dev/random",
	"/dev/urandom",
	"/dev/tty",
	"/dev/dtracehelper",
];

/**
 * Paths the sandbox must never be able to rewrite. The profile is read by `sandbox-exec` at
 * exec time, so a sandboxed command that edits it governs the *next* command; the policy files
 * govern every later session. Not configurable — a hostile project config must not be able to
 * switch this off.
 */
function guardPaths(profileDir: string, projectConfigPath: string | null): string[] {
	const paths = [profileDir, join(getAgentDir(), "extensions", CONFIG_NAME)];
	if (projectConfigPath) paths.push(projectConfigPath);
	return paths;
}

/** One profile per process + working directory (+ network variant when asking). */
function profileFileFor(profileDir: string, cwd: string, suffix = ""): string {
	const key = createHash("sha256").update(realPath(cwd)).digest("hex").slice(0, 12);
	return join(profileDir, `pi-sandbox-${process.pid}-${key}${suffix}.sb`);
}

/** Drop profiles belonging to pi processes that have exited. */
function pruneProfiles(profileDir: string): void {
	try {
		for (const f of readdirSync(profileDir)) {
			const pid = Number(/^pi-sandbox-(\d+)-/.exec(f)?.[1]);
			if (!pid || pid === process.pid) continue;
			try {
				process.kill(pid, 0);
			} catch {
				rmSync(join(profileDir, f), { force: true });
			}
		}
	} catch {
		// directory unreadable: nothing to prune
	}
}

function buildProfile(
	cfg: Config,
	cwd: string,
	profileDir: string,
	projectConfigPath: string | null,
	network: "allow" | "deny" | "proxy",
): string {
	const tmpdir = process.env.TMPDIR ? realPath(process.env.TMPDIR) : "/tmp";
	const l: string[] = [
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
	for (const p of cfg.filesystem.denyRead)
		if (!hasGlob(p)) for (const n of sbplNode(expand(p, cwd))) l.push(`(deny file-read* ${n})`);

	if (cfg.filesystem.allowWriteAll) l.push("(allow file-write*)");
	else {
		l.push("(deny file-write*)");
		for (const d of ALWAYS_WRITE) l.push(`(allow file-write* (literal ${JSON.stringify(d)}))`);
		l.push(`(allow file-write* (subpath ${JSON.stringify(tmpdir)}))`);
		for (const p of cfg.filesystem.allowWrite) l.push(`(allow file-write* (subpath ${JSON.stringify(realPath(expand(p, cwd)))}))`);
	}
	for (const p of cfg.filesystem.denyWrite)
		if (!hasGlob(p)) for (const n of sbplNode(expand(p, cwd))) l.push(`(deny file-write* ${n})`);

	if (network === "deny") l.push("(deny network*)");
	else if (network === "proxy") {
		// Only the local proxy is reachable. The proxy runs in pi's process,
		// outside this profile, and enforces per-connection approval.
		l.push("(deny network*)");
		l.push('(allow network-outbound (remote ip "localhost:*"))');
	} else {
		l.push("(allow network*)");
		// Seatbelt network addresses only accept "*" or "localhost" as the host, so
		// arbitrary domains/IPs cannot be filtered here. Ports are supported.
		for (const port of cfg.network.denyPorts) {
			l.push(`(deny network-outbound (remote tcp "*:${port}"))`);
			l.push(`(deny network-outbound (remote udp "*:${port}"))`);
		}
	}
	// Self-protection, emitted last so these denials win over any allowWrite that covers them.
	// The extensions directory is kernel-only: pi's own write/edit tools stay able to maintain
	// extension source, which is loaded at startup rather than at command time.
	for (const p of [...guardPaths(profileDir, projectConfigPath), join(getAgentDir(), "extensions")])
		for (const n of sbplNode(p)) l.push(`(deny file-write* ${n})`);
	return l.join("\n") + "\n";
}

interface ApprovalRequest {
	command: string;
	cwd: string;
	agent: string;
	/** Cache key for "for session" decisions. Defaults to a single command-wide key. */
	key?: string;
}

type ApprovalAnswer = "allow" | "deny" | "allow-session" | "deny-session";

/** Ask the parent pi process for network approval when this subagent has no UI. */
function requestApprovalOverSocket(request: ApprovalRequest): Promise<ApprovalAnswer> {
	const socketPath = process.env.PI_SANDBOX_APPROVAL_SOCKET;
	if (!socketPath) return Promise.resolve("deny");

	return new Promise((resolve) => {
		let settled = false;
		let buffer = "";
		let timer: NodeJS.Timeout | undefined;
		const socket = net.connect(socketPath);

		const finish = (answer: ApprovalAnswer) => {
			if (settled) return;
			settled = true;
			if (timer) clearTimeout(timer);
			socket.destroy();
			resolve(answer);
		};

		timer = setTimeout(() => finish("deny"), 10 * 60 * 1000);
		timer.unref?.();
		socket.on("connect", () => socket.write(`${JSON.stringify(request)}\n`));
		socket.on("data", (chunk) => {
			buffer += chunk.toString();
			const newline = buffer.indexOf("\n");
			if (newline === -1) return;
			try {
				const message = JSON.parse(buffer.slice(0, newline)) as { decision?: unknown };
				finish(
					message.decision === "allow" || message.decision === "allow-session" || message.decision === "deny-session"
						? message.decision
						: "deny",
				);
			} catch {
				finish("deny");
			}
		});
		socket.on("error", () => finish("deny"));
		socket.on("close", () => finish("deny"));
	});
}

const PROXY_ENV_KEYS = new Set([
	"HTTP_PROXY",
	"HTTPS_PROXY",
	"ALL_PROXY",
	"http_proxy",
	"https_proxy",
	"all_proxy",
	"NO_PROXY",
	"no_proxy",
	"NODE_USE_ENV_PROXY",
]);

function proxyEnvironment(url: string): Record<string, string> {
	return {
		HTTP_PROXY: url,
		HTTPS_PROXY: url,
		ALL_PROXY: url,
		http_proxy: url,
		https_proxy: url,
		all_proxy: url,
		NO_PROXY: "localhost,127.0.0.1,::1",
		no_proxy: "localhost,127.0.0.1,::1",
		NODE_USE_ENV_PROXY: "1",
	};
}

export default function (pi: ExtensionAPI) {
	const cwd = process.cwd();
	const initialConfig = loadConfig(cwd);
	let cfg = initialConfig.cfg;
	let projectConfigPath = initialConfig.projectConfigPath;
	let enabled = false;
	let profilePath: string | undefined;
	let profileAllowPath: string | undefined;
	let profileDenyPath: string | undefined;
	let profileDir: string | undefined;
	let networkMode: NetworkMode = "allow";
	let warnings: string[] = [];
	let sessionCtx: ExtensionContext | undefined;
	let sessionNetworkDecision: "allow" | "deny" | undefined;
	let proxy: NetworkProxy | undefined;
	let proxyStarting: Promise<NetworkProxy> | undefined;
	const proxyDecisions = new Map<string, "allow" | "deny">();

	async function promptForNetwork(ctx: ExtensionContext, request: ApprovalRequest): Promise<ApprovalAnswer> {
		const clean = (value: string) =>
			value.replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim().slice(0, 600);
		const agentName = clean(request.agent);
		const agent = agentName && agentName !== "main" ? `Subagent: ${agentName}\n` : "";
		const command = clean(request.command);
		const cwd = clean(request.cwd);
		const choice = await ctx.ui.select(
			`Network access requested\n${agent}CWD: ${cwd}\n$ ${command}`,
			["Allow once", "Allow for session", "Deny", "Deny for session"],
		);
		if (choice === "Allow once") return "allow";
		if (choice === "Allow for session") return "allow-session";
		if (choice === "Deny for session") return "deny-session";
		return "deny";
	}

	async function askNetworkApproval(
		command: string,
		runCwd: string,
		options: { key?: string; scope?: "command" | "proxy" } = {},
	): Promise<"allow" | "deny"> {
		const scope = options.scope ?? "command";
		if (scope === "command" && sessionNetworkDecision) return sessionNetworkDecision;
		if (scope === "proxy" && options.key && proxyDecisions.has(options.key)) {
			return proxyDecisions.get(options.key) === "allow" ? "allow" : "deny";
		}

		const request: ApprovalRequest = {
			command,
			cwd: runCwd,
			agent: process.env.PI_SUBAGENT_AGENT ?? "main",
			key: options.key,
		};
		let answer: ApprovalAnswer;
		if (process.env.PI_SANDBOX_APPROVAL_SOCKET) answer = await requestApprovalOverSocket(request);
		else if (sessionCtx?.hasUI) answer = await promptForNetwork(sessionCtx, request);
		else answer = "deny";

		if (answer === "allow-session") {
			if (scope === "proxy" && options.key) proxyDecisions.set(options.key, "allow");
			else sessionNetworkDecision = "allow";
			return "allow";
		}
		if (answer === "deny-session") {
			if (scope === "proxy" && options.key) proxyDecisions.set(options.key, "deny");
			else sessionNetworkDecision = "deny";
			return "deny";
		}
		return answer;
	}

	async function ensureProxy(): Promise<NetworkProxy> {
		if (proxy) return proxy;
		if (proxyStarting) return proxyStarting;
		proxyStarting = startNetworkProxy({
			denyPorts: cfg.network.denyPorts,
			denyDomains: cfg.network.denyDomains,
			allowDomains: cfg.network.allowDomains,
			ask: ({ host, port, label }) =>
				askNetworkApproval(label, process.cwd(), { key: `proxy:${host}:${port}`, scope: "proxy" }),
			onError: (message) => {
				if (sessionCtx?.hasUI) sessionCtx.ui.notify(`local-sandbox proxy: ${message}`, "warning");
			},
		})
			.then((handle) => {
				proxy = handle;
				return handle;
			})
			.finally(() => {
				proxyStarting = undefined;
			});
		return proxyStarting;
	}

	pi.registerFlag("no-sandbox", {
		description: "Disable local-sandbox (sandbox-exec + tool path policy)",
		type: "boolean",
		default: false,
	});
	pi.registerFlag("network-mode", {
		description: "Override local-sandbox network mode: allow, deny, ask, or proxy",
		type: "string",
	});

	function refresh(): void {
		const loaded = loadConfig(cwd);
		cfg = loaded.cfg;
		projectConfigPath = loaded.projectConfigPath;
		const flagMode = pi.getFlag("network-mode");
		if (flagMode === "allow" || flagMode === "deny" || flagMode === "ask" || flagMode === "proxy") {
			cfg.network.mode = flagMode;
		}
		enabled = cfg.enabled && !pi.getFlag("no-sandbox") && process.platform === "darwin" && existsSync(SANDBOX_EXEC);
		warnings = [];
		if (!enabled) {
			profilePath = undefined;
			profileDir = undefined;
			return;
		}

		profileDir = join(getAgentDir(), PROFILE_DIR_NAME);
		const dir = profileDir;
		const mode = networkModeOf(cfg);
		networkMode = mode;
		profilePath = undefined;
		profileAllowPath = undefined;
		profileDenyPath = undefined;

		const writeProfile = (network: "allow" | "deny" | "proxy", file: string): boolean => {
			try {
				writeFileSync(file, buildProfile(cfg, cwd, dir, projectConfigPath, network), { mode: 0o600 });
			} catch (e) {
				// Usual cause: this pi process is itself inside a foreign Seatbelt profile — a pi
				// launched from a sandboxed bash command — so it cannot write its own profile.
				const code = typeof e === "object" && e !== null && "code" in e ? String((e as { code: unknown }).code) : String(e);
				warnings.push(`Seatbelt ${network} profile unwritable (${code})`);
				return false;
			}

			// Validate the profile by actually applying it. This catches both syntax errors
			// and an environment where the process may not enter a Seatbelt sandbox.
			const probe = spawnSync(SANDBOX_EXEC, ["-f", file, "/usr/bin/true"], {
				timeout: 5000,
				encoding: "utf8",
			});
			if (probe.error || probe.status !== 0) {
				const detail = (probe.error?.message || probe.stderr || `exit ${probe.status}`).trim();
				warnings.push(`Seatbelt ${network} profile did not apply (${detail})`);
				return false;
			}
			return true;
		};

		try {
			mkdirSync(dir, { recursive: true, mode: 0o700 });
			pruneProfiles(dir);
		} catch (e) {
			const code = typeof e === "object" && e !== null && "code" in e ? String((e as { code: unknown }).code) : String(e);
			warnings.push(`Seatbelt profile directory unavailable (${code}) — layer 1 OFF`);
		}

		if (existsSync(dir)) {
			if (mode === "ask") {
				profileDenyPath = profileFileFor(dir, cwd, "-deny");
				profileAllowPath = profileFileFor(dir, cwd, "-allow");
				const denyOk = writeProfile("deny", profileDenyPath);
				const allowOk = writeProfile("allow", profileAllowPath);
				if (denyOk) profilePath = profileDenyPath;
				if (!allowOk) {
					profileAllowPath = undefined;
					if (denyOk) warnings.push("network.mode=ask: network-allowed profile unavailable; commands will run with network denied");
				}
				if (!denyOk) {
					profileAllowPath = undefined;
					profileDenyPath = undefined;
				}
			} else if (mode === "proxy") {
				const proxyCandidate = profileFileFor(dir, cwd, "-proxy");
				const allowCandidate = profileFileFor(dir, cwd, "-allow");
				const proxyOk = writeProfile("proxy", proxyCandidate);
				const allowOk = writeProfile("allow", allowCandidate);
				if (proxyOk) profilePath = proxyCandidate;
				if (allowOk) profileAllowPath = allowCandidate;
				if (!allowOk) warnings.push("network.mode=proxy: direct-network profile unavailable; `!` commands may have no network");
			} else {
				const candidate = profileFileFor(dir, cwd);
				if (writeProfile(mode, candidate)) profilePath = candidate;
			}
		}

		if (!profilePath) {
			warnings.push(
				mode === "ask" || mode === "proxy"
					? `layer 1 OFF; network.mode=${mode} is fail-closed and will refuse agent commands`
					: "layer 1 OFF; bash runs under the surrounding policy",
			);
		}

		if (mode !== "proxy" && proxy) {
			const oldProxy = proxy;
			proxy = undefined;
			void oldProxy.close();
		}

		// Layer 2 has to refuse exactly what the kernel refuses, or the two layers disagree.
		// Added after buildProfile so the profile does not emit these paths twice.
		cfg.filesystem.denyWrite = [...cfg.filesystem.denyWrite, ...guardPaths(dir, projectConfigPath)];

		if (cfg.network.denyDomains.length > 0 && mode !== "proxy")
			warnings.push("network.denyDomains is not supported by Seatbelt (hosts must be * or localhost); use network.mode=proxy for HTTP(S) domain filtering, or the sandbox-runtime extension");
		if ((mode === "ask" || mode === "proxy") && !sessionCtx?.hasUI && !process.env.PI_SANDBOX_APPROVAL_SOCKET)
			warnings.push(`network.mode=${mode} has no UI or approval socket — network requests will be denied`);
		if (existsSync(join(getAgentDir(), LEGACY_PROFILE_NAME)))
			warnings.push(`legacy shared profile still present: ${join(getAgentDir(), LEGACY_PROFILE_NAME)} — delete it after restarting all pi sessions`);
		if (!cfg.filesystem.allowWriteAll && !matchesReal(realPath(cwd), cfg.filesystem.allowWrite, cwd))
			warnings.push(`cwd not in allowWrite — writes will fail: ${cwd}`);
		if (!process.env.TMPDIR) warnings.push("TMPDIR unset — using /tmp");
		for (const p of cfg.filesystem.allowWrite)
			if (matchesReal(realPath(expand(p, cwd)), cfg.filesystem.denyRead, cwd)) warnings.push(`allowWrite "${p}" is inside denyRead`);
	}

	// ---------- layer 1: bash + `!` inside sandbox-exec ----------
	const sandboxedOps = (promptNetwork: boolean): BashOperations => ({
		async exec(command, runCwd, { onData, signal, timeout }) {
			let selectedProfile = profilePath;
			const env: NodeJS.ProcessEnv = { ...process.env };
			let useProxyEnv = false;
			if (networkMode === "ask") {
				if (!selectedProfile) {
					if (promptNetwork) {
						throw new Error(
							"local-sandbox: network.mode=ask requires layer 1, which is unavailable; refusing to run an agent command unsandboxed",
						);
					}
				} else if (!profileAllowPath) {
					selectedProfile = profileDenyPath ?? selectedProfile;
				} else if (!promptNetwork) {
					// `!` commands are user-initiated; do not ask the user to approve their own command.
					selectedProfile = profileAllowPath;
				} else {
					const decision = await askNetworkApproval(command, runCwd);
					selectedProfile = decision === "allow" ? profileAllowPath : (profileDenyPath ?? selectedProfile);
				}
			} else if (networkMode === "proxy") {
				if (!selectedProfile) {
					if (promptNetwork) {
						throw new Error(
							"local-sandbox: network.mode=proxy requires layer 1, which is unavailable; refusing to run an agent command unsandboxed",
						);
					}
				} else if (!promptNetwork) {
					// `!` commands are user-initiated; they get direct network when available.
					selectedProfile = profileAllowPath ?? selectedProfile;
				} else {
					const handle = await ensureProxy();
					Object.assign(env, proxyEnvironment(handle.url));
					useProxyEnv = true;
					selectedProfile = profilePath;
				}
			}

			const strip = cfg.envDeny.length
				? Object.keys(process.env)
						.filter((k) => !(useProxyEnv && PROXY_ENV_KEYS.has(k)))
						.filter((k) => cfg.envDeny.some((pat) => globToRegExp(pat).test(k)))
						.map((k) => `unset ${k};`)
						.join(" ")
				: "";
			const wrapped = `${strip} ${command}`.trim();
			const [bin, args] = selectedProfile
				? ([SANDBOX_EXEC, ["-f", selectedProfile, "bash", "-c", wrapped]] as const)
				: ([process.env.SHELL ?? "/bin/bash", ["-c", wrapped]] as const);

			return new Promise((resolve, reject) => {
				const child = spawn(bin, args, { cwd: runCwd, detached: true, stdio: ["ignore", "pipe", "pipe"], env });
				let timedOut = false;
				let timer: NodeJS.Timeout | undefined;
				if (timeout !== undefined && timeout > 0) {
					timer = setTimeout(() => {
						timedOut = true;
						try {
							process.kill(-child.pid!, "SIGKILL");
						} catch {
							child.kill("SIGKILL");
						}
					}, timeout * 1000);
				}
				child.stdout?.on("data", onData);
				child.stderr?.on("data", onData);
				child.on("error", (err) => (timer && clearTimeout(timer), reject(err)));
				const abort = () => {
					try {
						process.kill(-child.pid!, "SIGKILL");
					} catch {
						child.kill("SIGKILL");
					}
				};
				signal?.addEventListener("abort", abort, { once: true });
				child.on("close", (code) => {
					if (timer) clearTimeout(timer);
					signal?.removeEventListener("abort", abort);
					if (signal?.aborted) reject(new Error("aborted"));
					else if (timedOut) reject(new Error(`timeout:${timeout}`));
					else resolve({ exitCode: code });
				});
			});
		},
	});

	pi.registerTool({
		...createBashToolDefinition(cwd, {
			operations: {
				exec: (command, runCwd, opts) =>
					enabled ? sandboxedOps(true).exec(command, runCwd, opts) : localBashOps().exec(command, runCwd, opts),
			},
		}),
		label: "bash (sandboxed)",
	});

	let _local: BashOperations | undefined;
	function localBashOps(): BashOperations {
		if (!_local) {
			// eslint-disable-next-line @typescript-eslint/no-var-requires
			const { createLocalBashOperations } = require("@earendil-works/pi-coding-agent") as {
				createLocalBashOperations: (o?: { shellPath?: string }) => BashOperations;
			};
			_local = createLocalBashOperations();
		}
		return _local;
	}

	// ---------- layer 2: path policy for non-shell tools ----------
	const PATH_ARG: Record<string, string> = { read: "path", write: "path", edit: "path", grep: "path", find: "path", ls: "path" };

	pi.on("tool_call", (event) => {
		if (!enabled) return undefined;
		const arg = PATH_ARG[event.toolName];
		if (!arg) return undefined;
		const raw = event.input[arg];
		if (typeof raw !== "string" || !raw) return undefined;

		const abs = realPath(expand(raw, cwd));
		const isWrite = event.toolName === "write" || event.toolName === "edit";
		if (isWrite) {
			if (matchesReal(abs, cfg.filesystem.denyWrite, cwd))
				return { block: true, reason: `local-sandbox: write blocked (${raw}) — denied by denyWrite` };
			if (!cfg.filesystem.allowWriteAll && !matchesReal(abs, cfg.filesystem.allowWrite, cwd))
				return { block: true, reason: `local-sandbox: write blocked (${raw}) — outside allowWrite` };
		}
		if (matchesReal(abs, cfg.filesystem.denyRead, cwd))
			return { block: true, reason: `local-sandbox: access blocked (${raw}) — denied by denyRead` };
		return undefined;
	});

	pi.on("user_bash", () => (enabled ? { operations: sandboxedOps(false) } : undefined));

	// ---------- status + commands ----------
	pi.on("session_start", (_e, ctx) => {
		sessionCtx = ctx;
		sessionNetworkDecision = undefined;
		proxyDecisions.clear();
		if (proxy) {
			const oldProxy = proxy;
			proxy = undefined;
			void oldProxy.close();
		}
		refresh();
		if (!enabled) {
			if (cfg.enabled) ctx.ui.notify("local-sandbox: DISABLED", "warning");
			return;
		}
		const net =
			networkMode === "deny"
				? "offline"
				: networkMode === "ask"
					? "net ask"
					: networkMode === "proxy"
						? "net proxy"
						: "net open";
		const w = cfg.filesystem.allowWriteAll ? "any" : cfg.filesystem.allowWrite.join(",");
		const mode = profilePath ? "🔒" : "⚠️ layer1 off";
		ctx.ui.setStatus("local-sandbox", ctx.ui.theme.fg(profilePath ? "accent" : "warning", `${mode} ${net} · write: ${w}`));
		if (cfg.notify) ctx.ui.notify(warnings.length ? `local-sandbox: ${warnings.join("; ")}` : "local-sandbox active", warnings.length ? "warning" : "info");
	});

	pi.on("session_shutdown", async () => {
		if (proxy) {
			const oldProxy = proxy;
			proxy = undefined;
			await oldProxy.close();
		}
	});

	pi.registerCommand("sandbox", {
		description: "Show (or self-test) the local sandbox policy",
		handler: async (args, ctx) => {
			refresh();
			if (!enabled) return ctx.ui.notify("local-sandbox is disabled", "warning");
			if (args.trim() === "test") {
				if (!profilePath) {
					return ctx.ui.notify(
						`local-sandbox: layer 1 is unavailable, so there is no profile to test.\n${warnings.join("\n")}`,
						"warning",
					);
				}
				const r = await selfTest(cfg, cwd, profilePath);
				return ctx.ui.notify(r.join("\n"), r.some((x) => x.startsWith("FAIL")) ? "error" : "info");
			}
			const ports =
				cfg.network.denyPorts.length > 0 ? `; denied ports ${cfg.network.denyPorts.join(",")}` : "";
			const profileLabel =
				profilePath ??
				(networkMode === "ask" || networkMode === "proxy"
					? `NONE — layer 1 unavailable; agent commands are refused (${networkMode} mode is fail-closed)`
					: "NONE — layer 1 disabled, bash runs under the surrounding policy");
			const networkLabel =
				networkMode === "deny"
					? "BLOCKED (all shell network)"
					: networkMode === "ask"
						? `ask before each agent command${
								!profilePath
									? " (layer 1 unavailable; commands refused)"
									: profileAllowPath
										? ""
										: " (allow profile unavailable; network denied)"
							}${ports}`
						: networkMode === "proxy"
							? `proxy (ask per HTTP(S) host${profilePath ? "" : "; layer 1 unavailable, commands refused"})${ports}`
							: `allowed${ports}`;
			const denyDomainsLabel = cfg.network.denyDomains.length
				? `${cfg.network.denyDomains.join(", ")} ${networkMode === "proxy" ? "(enforced by proxy)" : "(unsupported by Seatbelt; ignored)"}`
				: "(none)";
			const proxyLabel =
				networkMode === "proxy"
					? (proxy?.url ?? "starts on the first agent bash command")
					: "(not used)";
			return ctx.ui.notify(
				[
					`profile: ${profileLabel}`,
					`proxy: ${proxyLabel}`,
					`project config: ${projectConfigPath ?? "(none found)"}`,
					`network: ${networkLabel}`,
					`denyDomains: ${denyDomainsLabel}`,
					`read denied:  ${cfg.filesystem.denyRead.join(", ") || "(none)"}`,
					`write allowed: ${cfg.filesystem.allowWriteAll ? "(everything)" : cfg.filesystem.allowWrite.join(", ") || "(nothing)"}`,
					`always writable: /dev/null, $TMPDIR (${process.env.TMPDIR ?? "/tmp"})`,
					`write denied: ${cfg.filesystem.denyWrite.join(", ") || "(none)"}`,
					`guardrails write-protected: ${(profileDir ? guardPaths(profileDir, projectConfigPath) : []).join(", ")} (+ ${join(getAgentDir(), "extensions")} for shell commands)`,
					`env stripped: ${cfg.envDeny.join(", ") || "(none)"}`,
					`warnings: ${warnings.join("; ") || "(none)"}`,
				].join("\n"),
				"info",
			);
		},
	});
}

async function selfTest(cfg: Config, cwd: string, profilePath: string): Promise<string[]> {
	const run = (cmd: string) =>
		new Promise<{ code: number | null; out: string }>((res) => {
			const c = spawn(SANDBOX_EXEC, ["-f", profilePath, "bash", "-c", cmd], { cwd });
			let out = "";
			c.stdout.on("data", (d) => (out += d));
			c.stderr.on("data", (d) => (out += d));
			c.on("close", (code) => res({ code, out }));
		});

	const r: string[] = [];
	const tmpOk = cfg.filesystem.allowWriteAll || matchesReal("/private/tmp", cfg.filesystem.allowWrite, cwd);
	const p1 = await run("echo x > /tmp/.pi-sbx-probe && rm /tmp/.pi-sbx-probe");
	r.push(`${(p1.code === 0) === tmpOk ? "PASS" : "FAIL"}  /tmp write ${tmpOk ? "allowed" : "blocked"}`);

	const outside = join(homedir(), ".sbx-probe");
	const outsideOk = cfg.filesystem.allowWriteAll || matchesReal(outside, cfg.filesystem.allowWrite, cwd);
	const p2 = await run(`echo x > ${outside} && rm ${outside}`);
	r.push(`${(p2.code === 0) === outsideOk ? "PASS" : "FAIL"}  write outside allowWrite ${outsideOk ? "allowed" : "blocked"}`);

	if (cfg.filesystem.denyRead.length) {
		const target = expand(cfg.filesystem.denyRead[0], cwd);
		const p3 = await run(`ls ${target} >/dev/null 2>&1; head -c1 ${target}/. 2>&1`);
		r.push(`${p3.code !== 0 ? "PASS" : "FAIL"}  denyRead ${cfg.filesystem.denyRead[0]} blocked`);
	}
	if (networkModeOf(cfg) !== "allow") {
		const p4 = await run("curl -s -m 5 -o /dev/null https://example.com");
		r.push(`${p4.code !== 0 ? "PASS" : "FAIL"}  network blocked`);
	}
	return r;
}
