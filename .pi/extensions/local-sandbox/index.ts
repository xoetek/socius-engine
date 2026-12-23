/**
 * Provenance: internal socius-engine workflow tooling vendored from the repository owner's
 * ~/.pi/agent/extensions; no third-party package. Distributed under the repository MIT license.
 *
 * local-sandbox — zero-download OS-level sandboxing for pi (macOS · Linux · Windows)
 *
 * Uses only Node built-ins plus whatever kernel sandbox the OS already provides:
 *   - macOS: Apple's built-in `/usr/bin/sandbox-exec` (Seatbelt);
 *   - Linux: `bubblewrap` (`bwrap`), if installed;
 *   - everything else (Windows, or a host without the native helper): no kernel
 *     layer, but the tool path policy below still applies.
 * No npm install, no Docker, no VM.
 *
 * Two enforcement layers:
 *  1. Kernel layer (when available): the `bash` tool and your `!` commands run
 *     inside a kernel sandbox. File writes are restricted to allowWrite,
 *     sensitive paths are unreadable, network is optionally blocked or
 *     port-restricted, and the policy files cannot be rewritten from inside.
 *     The macOS backend writes one SBPL profile per process + cwd
 *     (<agentDir>/sandbox/pi-sandbox-<pid>-<hash>*.sb); the Linux backend builds
 *     a bubblewrap invocation per command. Concurrent pi sessions and subagents
 *     therefore cannot overwrite each other's policy.
 *  2. Tool policy (all platforms): `read` / `write` / `edit` / `grep` / `find` /
 *     `ls` do not go through a shell, so their paths are checked against the
 *     same policy and blocked.
 *
 * Self-protection (not configurable): the generated profiles, both policy files,
 * the agent-level files/directories (bin, settings.json, models-store.json,
 * trust.json, extensions/) are write-denied inside the kernel sandbox and in the
 * tool policy, so a sandboxed command or write/edit tool cannot rewrite the rules
 * or agent installation it is about to obey.
 *
 * Config (merged; project wins over global; project found by walking up):
 *   ~/.pi/agent/extensions/local-sandbox.json
 *   <project>/.pi/local-sandbox.json
 *
 * Network modes:
 *   allow — shell network allowed (denyPorts still applies where supported)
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
 *   /sandbox test      # self-test the real kernel sandbox
 */

import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import * as net from "node:net";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve as resolvePath } from "node:path";
import type { BashOperations, ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { selectBackend } from "./lib/backends/select.ts";
import {
	PROFILE_DIR_NAME,
	type BackendPreference,
	type KernelNetwork,
	type SandboxBackend,
	type SandboxPolicy,
} from "./lib/backends/types.ts";
import { PROXY_ENV_KEYS, startNetworkProxy, type NetworkProxy } from "./lib/local-sandbox-proxy.ts";
import { recordHeadlessDenial } from "./lib/headless-approvals.ts";
import {
	expand,
	findProjectConfig,
	globToRegExp,
	hasGlob,
	IS_WINDOWS,
	matchesReal,
	realPath,
	sessionPath,
} from "./lib/policy.ts";

const CONFIG_NAME = "local-sandbox.json";

type NetworkMode = "allow" | "deny" | "ask" | "proxy";

export interface Config {
	enabled: boolean;
	/** Kernel backend to use; `auto` picks the one belonging to this OS. */
	backend: BackendPreference;
	/** Refuse shell commands when no kernel sandbox can be armed. */
	requireKernelSandbox: boolean;
	network: {
		mode?: NetworkMode;
		offline: boolean;
		denyDomains: string[];
		allowDomains: string[];
		denyPorts: number[];
		allowLoopbackPorts: number[];
		allowUnixSockets: string[];
	};
	filesystem: { denyRead: string[]; allowWrite: string[]; denyWrite: string[]; allowWriteAll: boolean };
	envDeny: string[];
	envAllow: string[];
	notify: boolean;
}

function networkModeOf(cfg: Config): NetworkMode {
	return cfg.network.mode ?? (cfg.network.offline ? "deny" : "allow");
}

const isNetworkMode = (value: unknown): value is NetworkMode =>
	value === "allow" || value === "deny" || value === "ask" || value === "proxy";

const isBackendPreference = (value: unknown): value is BackendPreference =>
	value === "auto" || value === "seatbelt" || value === "bubblewrap" || value === "none";

/** `/tmp` is the POSIX default; Windows has no such path, so use the real temp dir. */
const DEFAULT_TMP = IS_WINDOWS ? tmpdir() : "/tmp";

const DEFAULTS: Config = {
	enabled: true,
	backend: "auto",
	requireKernelSandbox: false,
	network: {
		offline: false,
		denyDomains: [],
		allowDomains: [],
		denyPorts: [],
		// Explicit loopback ports for proxy mode; the proxy port itself is added at runtime.
		allowLoopbackPorts: [7687, 7474, 7688],
		// Unix-domain socket paths allowed in proxy mode (macOS Docker Desktop socket is wired
		// into the generated project policy); empty means no socket allow rule at all.
		allowUnixSockets: [],
	},
	filesystem: {
		denyRead: [
			"~/.ssh",
			"~/.aws",
			"~/.gnupg",
			"~/.config/gcloud",
			"~/.docker/config.json",
			"~/.pi/agent/auth.json",
			".env",
			"**/.env",
			"*.local.env",
			"**/*.local.env",
			".env.local",
			"**/.env.local",
		],
		allowWrite: [".", DEFAULT_TMP],
		denyWrite: [".env", ".env.*", "*.pem", "*.key", "~/.pi/agent/auth.json"],
		allowWriteAll: false,
	},
	// Strip generic secrets from sandboxed shell commands. Model-provider keys stay available
	// by default so provider-backed gates can run inside the role sandbox; override envAllow
	// in local policy if you want them stripped too.
	envDeny: ["*_API_KEY", "*_TOKEN", "*_SECRET", "AWS_*", "GH_TOKEN", "GITHUB_TOKEN"],
	envAllow: ["LLM_API_KEY", "LLM_SYSTEM2_API_KEY"],
	notify: true,
};

// The Pi runtime is loaded lazily so the pure config/policy helpers are importable in tests
// without the host package installed.
function piRequire(): typeof import("@earendil-works/pi-coding-agent") {
	// eslint-disable-next-line @typescript-eslint/no-var-requires
	return require("@earendil-works/pi-coding-agent") as typeof import("@earendil-works/pi-coding-agent");
}
function getAgentDir(): string {
	return piRequire().getAgentDir();
}
function createBashToolDefinition(cwd: string, options?: { operations?: BashOperations }): any {
	return piRequire().createBashToolDefinition(cwd, options);
}
function globalConfigPath(): string {
	return join(getAgentDir(), "extensions", CONFIG_NAME);
}

/**
 * Paths the sandbox must never be able to rewrite. The profile is read by the
 * kernel at exec time, so a sandboxed command that edits it governs the *next*
 * command; the policy files govern every later session. Not configurable — a
 * hostile project config must not be able to switch this off.
 */
function guardPaths(profileDir: string, projectConfigPath: string | null, agentDir = getAgentDir()): string[] {
	const paths = [
		profileDir,
		join(agentDir, "extensions", CONFIG_NAME),
		join(agentDir, "bin"),
		join(agentDir, "settings.json"),
		join(agentDir, "models-store.json"),
		join(agentDir, "trust.json"),
		join(agentDir, "extensions"),
	];
	if (projectConfigPath) paths.push(projectConfigPath);
	return paths;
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

export function loadConfig(
	cwd: string,
	overrides: { globalConfigPath?: string | null } = {},
): { cfg: Config; projectConfigPath: string | null } {
	const cfg: Config = JSON.parse(JSON.stringify(DEFAULTS));
	const projectConfigPath = findProjectConfig(cwd);
	const globalPath = overrides.globalConfigPath === undefined ? globalConfigPath() : overrides.globalConfigPath;
	for (const p of [globalPath, projectConfigPath]) {
		if (!p || !existsSync(p)) continue;
		try {
			const o = JSON.parse(readFileSync(p, "utf8")) as {
				enabled?: unknown;
				backend?: unknown;
				requireKernelSandbox?: unknown;
				network?: {
					mode?: unknown;
					offline?: unknown;
					denyDomains?: unknown;
					allowDomains?: unknown;
					denyPorts?: unknown;
					allowLoopbackPorts?: unknown;
					allowUnixSockets?: unknown;
				};
				filesystem?: Record<string, unknown>;
				envDeny?: unknown;
				envAllow?: unknown;
				notify?: unknown;
			};
			if (typeof o.enabled === "boolean") cfg.enabled = o.enabled;
			if (isBackendPreference(o.backend)) cfg.backend = o.backend;
			if (typeof o.requireKernelSandbox === "boolean") cfg.requireKernelSandbox = o.requireKernelSandbox;
			if (o.network && typeof o.network === "object") {
				if (isNetworkMode(o.network.mode)) cfg.network.mode = o.network.mode;
				if (typeof o.network.offline === "boolean") cfg.network.offline = o.network.offline;
				cfg.network.denyDomains = stringList(o.network.denyDomains) ?? cfg.network.denyDomains;
				cfg.network.allowDomains = stringList(o.network.allowDomains) ?? cfg.network.allowDomains;
				cfg.network.denyPorts = portList(o.network.denyPorts) ?? cfg.network.denyPorts;
				cfg.network.allowLoopbackPorts =
					portList(o.network.allowLoopbackPorts) ?? cfg.network.allowLoopbackPorts;
				cfg.network.allowUnixSockets =
					stringList(o.network.allowUnixSockets) ?? cfg.network.allowUnixSockets;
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
			if (Array.isArray(o.envAllow)) cfg.envAllow = stringList(o.envAllow) ?? cfg.envAllow;
			if (typeof o.notify === "boolean") cfg.notify = o.notify;
		} catch (e) {
			console.error(`local-sandbox: could not parse ${p}: ${e}`);
		}
	}
	return { cfg, projectConfigPath };
}

export interface SandboxPolicyInputs {
	cwd: string;
	agentDir: string;
	profileDir: string;
	projectConfigPath: string | null;
	proxyUrl?: string;
}

/** Pure config -> policy mapping shared by the extension and the policy tests. */
export function buildSandboxPolicy(cfg: Config, inputs: SandboxPolicyInputs): SandboxPolicy {
	const ports = new Set(cfg.network.allowLoopbackPorts);
	if (inputs.proxyUrl) {
		try {
			const port = Number(new URL(inputs.proxyUrl).port);
			if (Number.isInteger(port) && port > 0) ports.add(port);
		} catch {
			// proxy URL is always http://127.0.0.1:<port>; ignore parse failure
		}
	}
	return {
		cwd: inputs.cwd,
		agentDir: inputs.agentDir,
		profileDir: inputs.profileDir,
		tmpdir: realPath(tmpdir()),
		allowWriteAll: cfg.filesystem.allowWriteAll,
		allowWrite: cfg.filesystem.allowWrite,
		denyWrite: cfg.filesystem.denyWrite,
		denyRead: cfg.filesystem.denyRead,
		guardPaths: guardPaths(inputs.profileDir, inputs.projectConfigPath, inputs.agentDir),
		denyPorts: cfg.network.denyPorts,
		allowLoopbackPorts: [...ports].sort((a, b) => a - b),
		allowUnixSockets: [...cfg.network.allowUnixSockets],
	};
}

/** Kernel variants a mode may need: ask/proxy fall back to a direct-network variant for `!` commands. */
function networksFor(mode: NetworkMode): KernelNetwork[] {
	if (mode === "ask") return ["deny", "allow"];
	if (mode === "proxy") return ["proxy", "allow"];
	return [mode];
}

function primaryNetwork(mode: NetworkMode): KernelNetwork {
	if (mode === "ask") return "deny";
	if (mode === "proxy") return "proxy";
	return mode;
}

interface ApprovalRequest {
	command: string;
	cwd: string;
	agent: string;
	/** Cache key for "for session" decisions. Defaults to a single command-wide key. */
	key?: string;
}

const headlessDeniedKeys = new Set<string>();

/** Record headless network denials (audit trail + architect approval queue). */
function logHeadlessDenial(request: ApprovalRequest): void {
	const root = process.env.PI_CONTRACT_ROOT || process.env.PI_GATE_ROOT || process.cwd();
	const dedupeKey = `${request.agent}|${request.cwd}|${request.key ?? request.command}`;
	if (headlessDeniedKeys.has(dedupeKey)) return;
	headlessDeniedKeys.add(dedupeKey);
	try {
		recordHeadlessDenial(root, request);
	} catch {
		// Best effort: denial logging must never affect the sandbox decision.
	}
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

type CommandPlan =
	| { kind: "local" }
	| { kind: "sandbox"; network: KernelNetwork; proxy?: NetworkProxy };

const shellQuote = (value: string) => `'${value.replace(/'/g, `'\\''`)}'`;

export default function (pi: ExtensionAPI) {
	const cwd = process.cwd();
	const initialConfig = loadConfig(cwd);
	let cfg = initialConfig.cfg;
	let projectConfigPath = initialConfig.projectConfigPath;
	let enabled = false;
	let backend: SandboxBackend | undefined;
	let layer1 = false;
	let available: Set<KernelNetwork> = new Set();
	let profilePaths: Partial<Record<KernelNetwork, string>> = {};
	let networkMode: NetworkMode = "allow";
	let profileDir: string | undefined;
	let warnings: string[] = [];
	let sessionCtx: ExtensionContext | undefined;
	let sessionNetworkDecision: "allow" | "deny" | undefined;
	let proxy: NetworkProxy | undefined;
	let proxyFor: string | undefined;
	let proxyStarting: Promise<NetworkProxy> | undefined;
	const proxyDecisions = new Map<string, "allow" | "deny">();

	async function promptForNetwork(ctx: ExtensionContext, request: ApprovalRequest): Promise<ApprovalAnswer> {
		const clean = (value: string) =>
			value.replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim().slice(0, 600);
		const agentName = clean(request.agent);
		const agent = agentName && agentName !== "main" ? `Subagent: ${agentName}\n` : "";
		const command = clean(request.command);
		const cwdLabel = clean(request.cwd);
		const choice = await ctx.ui.select(
			`Network access requested\n${agent}CWD: ${cwdLabel}\n$ ${command}`,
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
		else {
			logHeadlessDenial(request);
			answer = "deny";
		}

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
		// Linux sandboxes get their own network namespace, so they reach the proxy
		// through a Unix socket instead of the host's loopback interface.
		const unixSocketPath =
			backend?.id === "bubblewrap" && profileDir ? sessionPath(profileDir, cwd, "", ".sock") : undefined;
		proxyStarting = startNetworkProxy({
			denyPorts: cfg.network.denyPorts,
			denyDomains: cfg.network.denyDomains,
			allowDomains: cfg.network.allowDomains,
			allowLoopbackPorts: cfg.network.allowLoopbackPorts,
			unixSocketPath,
			ask: ({ host, port, label }) =>
				askNetworkApproval(label, process.cwd(), { key: `proxy:${host}:${port}`, scope: "proxy" }),
			onError: (message) => {
				if (sessionCtx?.hasUI) sessionCtx.ui.notify(`local-sandbox proxy: ${message}`, "warning");
			},
		})
			.then((handle) => {
				proxy = handle;
				proxyFor = backend?.id;
				return handle;
			})
			.finally(() => {
				proxyStarting = undefined;
			});
		return proxyStarting;
	}

	function closeProxy(): void {
		if (!proxy) return;
		const old = proxy;
		proxy = undefined;
		proxyFor = undefined;
		void old.close();
	}

	pi.registerFlag("no-sandbox", {
		description: "Disable local-sandbox (kernel sandbox + tool path policy)",
		type: "boolean",
		default: false,
	});
	pi.registerFlag("network-mode", {
		description: "Override local-sandbox network mode: allow, deny, ask, or proxy",
		type: "string",
	});

	function buildPolicy(dir: string): SandboxPolicy {
		return buildSandboxPolicy(cfg, {
			cwd,
			agentDir: getAgentDir(),
			profileDir: dir,
			projectConfigPath,
			proxyUrl: proxy?.url,
		});
	}

	function addPolicyWarnings(): void {
		const active = backend!;
		if (!layer1) {
			warnings.push(
				cfg.requireKernelSandbox
					? "no kernel sandbox is armed; shell commands are refused (requireKernelSandbox=true)"
					: "no kernel sandbox is armed; shell commands run with the surrounding OS permissions",
			);
		}
		if (networkMode === "ask" || networkMode === "proxy") {
			if (!layer1) warnings.push(`network.mode=${networkMode} requires layer 1 and will refuse agent shell commands`);
			else if (networkMode === "ask" && !available.has("allow"))
				warnings.push("network.mode=ask: network-allowed variant unavailable; commands will run with network denied");
			else if (networkMode === "proxy" && !available.has("allow"))
				warnings.push("network.mode=proxy: direct-network variant unavailable; `!` commands will have no network");
		}
		if (networkMode === "deny" && !layer1)
			warnings.push("network.mode=deny cannot be enforced without layer 1; shell commands keep network access");
		if (cfg.network.denyDomains.length > 0 && networkMode !== "proxy")
			warnings.push(`network.denyDomains is enforced only in network.mode=proxy; ${active.label} cannot match domains`);
		if (cfg.network.denyPorts.length > 0 && networkMode !== "proxy" && !active.capabilities.portFilter)
			warnings.push(`network.denyPorts is not supported by ${active.label}; use network.mode=proxy`);
		if ((networkMode === "ask" || networkMode === "proxy") && !sessionCtx?.hasUI && !process.env.PI_SANDBOX_APPROVAL_SOCKET)
			warnings.push(`network.mode=${networkMode} has no UI or approval socket — network requests will be denied`);
		if (!cfg.filesystem.allowWriteAll && !matchesReal(realPath(cwd), cfg.filesystem.allowWrite, cwd))
			warnings.push(`cwd not in allowWrite — writes will fail: ${cwd}`);
		for (const p of cfg.filesystem.allowWrite)
			if (!hasGlob(p) && matchesReal(realPath(expand(p, cwd)), cfg.filesystem.denyRead, cwd))
				warnings.push(`allowWrite "${p}" is inside denyRead`);
	}

	async function refresh(): Promise<void> {
		const loaded = loadConfig(cwd);
		cfg = loaded.cfg;
		projectConfigPath = loaded.projectConfigPath;
		const flagMode = pi.getFlag("network-mode");
		if (isNetworkMode(flagMode)) cfg.network.mode = flagMode;

		enabled = cfg.enabled && !pi.getFlag("no-sandbox");
		warnings = [];
		if (!enabled) {
			backend?.dispose();
			backend = undefined;
			layer1 = false;
			available = new Set();
			profilePaths = {};
			profileDir = undefined;
			closeProxy();
			return;
		}

		networkMode = networkModeOf(cfg);
		const selected = selectBackend(cfg.backend);
		if (backend && backend.id !== selected.id) {
			backend.dispose();
			closeProxy();
		}
		backend = selected;
		profileDir = join(getAgentDir(), PROFILE_DIR_NAME);

		if (networkMode === "proxy" && selected.capabilities.proxy) {
			try {
				mkdirSync(profileDir, { recursive: true, mode: 0o700 });
				await ensureProxy();
			} catch (error) {
				warnings.push(`proxy failed to start: ${error instanceof Error ? error.message : String(error)}`);
			}
		}

		const policy = buildPolicy(profileDir);
		const prepared = backend.prepare(policy, networksFor(networkMode));
		warnings.push(...prepared.warnings);
		available = prepared.available;
		profilePaths = prepared.profilePaths ?? {};
		layer1 = prepared.ok && available.has(primaryNetwork(networkMode));

		if (networkMode !== "proxy") closeProxy();
		else if (proxy && proxyFor !== backend.id) closeProxy();

		// Layer 2 has to refuse exactly what the kernel refuses, or the two layers disagree.
		// Added after prepare so the kernel policy does not emit these paths twice.
		cfg.filesystem.denyWrite = [...cfg.filesystem.denyWrite, ...guardPaths(profileDir, projectConfigPath)];

		addPolicyWarnings();
	}

	async function planCommand(promptNetwork: boolean, command: string, runCwd: string): Promise<CommandPlan> {
		if (networkMode === "ask") {
			if (!layer1) {
				if (promptNetwork) {
					throw new Error(
						"local-sandbox: network.mode=ask requires layer 1, which is unavailable; refusing to run an agent command unsandboxed",
					);
				}
				return { kind: "local" };
			}
			if (!available.has("allow")) return { kind: "sandbox", network: "deny" };
			// `!` commands are user-initiated; do not ask the user to approve their own command.
			if (!promptNetwork) return { kind: "sandbox", network: "allow" };
			const decision = await askNetworkApproval(command, runCwd);
			return { kind: "sandbox", network: decision === "allow" ? "allow" : "deny" };
		}

		if (networkMode === "proxy") {
			if (!layer1) {
				if (promptNetwork) {
					throw new Error(
						"local-sandbox: network.mode=proxy requires layer 1, which is unavailable; refusing to run an agent command unsandboxed",
					);
				}
				return { kind: "local" };
			}
			// `!` commands get direct network when the direct variant exists.
			if (!promptNetwork) return { kind: "sandbox", network: available.has("allow") ? "allow" : "deny" };
			const handle = await ensureProxy();
			return { kind: "sandbox", network: "proxy", proxy: handle };
		}

		if (networkMode === "deny") {
			if (!layer1) return { kind: "local" };
			return { kind: "sandbox", network: "deny" };
		}

		if (!layer1) return { kind: "local" };
		return { kind: "sandbox", network: "allow" };
	}

	// ---------- layer 1: bash + `!` inside the kernel sandbox ----------
	const sandboxedOps = (promptNetwork: boolean): BashOperations => ({
		async exec(command, runCwd, { onData, signal, timeout }) {
			const plan = await planCommand(promptNetwork, command, runCwd);
			const useProxyEnv = plan.kind === "sandbox" && plan.network === "proxy";
			const envMatches = (key: string, patterns: string[]) =>
				patterns.some((pat) => globToRegExp(pat).test(key));
			const strip = cfg.envDeny.length
				? Object.keys(process.env)
						.filter((k) => !(useProxyEnv && PROXY_ENV_KEYS.has(k)))
						.filter((k) => envMatches(k, cfg.envDeny) && !envMatches(k, cfg.envAllow))
						.map((k) => `unset ${k};`)
						.join(" ")
				: "";
			const wrapped = `${strip} ${command}`.trim();

			if (plan.kind === "local") {
				if (cfg.requireKernelSandbox) {
					throw new Error(
						"local-sandbox: no kernel sandbox is available; refusing to run a shell command (requireKernelSandbox=true)",
					);
				}
				return localBashOps().exec(wrapped, runCwd, { onData, signal, timeout });
			}

			const spec = backend!.wrap({
				command: wrapped,
				cwd: runCwd,
				shell: "bash",
				network: plan.network,
				proxy: plan.proxy ? { url: plan.proxy.url, unixSocketPath: plan.proxy.unixSocketPath } : undefined,
			});
			const env = spec.env ? { ...process.env, ...spec.env } : { ...process.env };

			return new Promise((resolve, reject) => {
				const child = spawn(spec.bin, spec.args, {
					cwd: runCwd,
					detached: !IS_WINDOWS,
					stdio: ["ignore", "pipe", "pipe"],
					env,
				});
				let timedOut = false;
				let timer: NodeJS.Timeout | undefined;
				let cleanedUp = false;
				const runCleanup = () => {
					if (cleanedUp) return;
					cleanedUp = true;
					spec.cleanup?.();
				};
				const kill = () => {
					if (IS_WINDOWS) {
						child.kill("SIGKILL");
						return;
					}
					try {
						process.kill(-child.pid!, "SIGKILL");
					} catch {
						child.kill("SIGKILL");
					}
				};
				if (timeout !== undefined && timeout > 0) {
					timer = setTimeout(() => {
						timedOut = true;
						kill();
					}, timeout * 1000);
				}
				child.stdout?.on("data", onData);
				child.stderr?.on("data", onData);
				child.on("error", (err) => {
					if (timer) clearTimeout(timer);
					runCleanup();
					reject(err);
				});
				signal?.addEventListener("abort", kill, { once: true });
				child.on("close", (code) => {
					if (timer) clearTimeout(timer);
					signal?.removeEventListener("abort", kill);
					runCleanup();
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

	// ---------- layer 2: path policy for non-shell tools (all platforms) ----------
	const PATH_ARG: Record<string, string> = { read: "path", write: "path", edit: "path", grep: "path", find: "path", ls: "path" };

	pi.on("tool_call", (event) => {
		if (!enabled) return undefined;
		const arg = PATH_ARG[event.toolName];
		if (!arg) return undefined;
		const raw = (event.input as Record<string, unknown>)[arg];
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
	pi.on("session_start", async (_e, ctx) => {
		sessionCtx = ctx;
		sessionNetworkDecision = undefined;
		proxyDecisions.clear();
		closeProxy();
		await refresh();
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
		const mode = layer1 ? "🔒" : "⚠️ layer1 off";
		ctx.ui.setStatus(
			"local-sandbox",
			ctx.ui.theme.fg(layer1 ? "accent" : "warning", `${mode} ${backend!.id} ${net} · write: ${w}`),
		);
		if (cfg.notify)
			ctx.ui.notify(
				warnings.length ? `local-sandbox: ${warnings.join("; ")}` : `local-sandbox active (${backend!.label})`,
				warnings.length ? "warning" : "info",
			);
	});

	pi.on("session_shutdown", async () => {
		backend?.dispose();
		if (proxy) {
			const oldProxy = proxy;
			proxy = undefined;
			proxyFor = undefined;
			await oldProxy.close();
		}
	});

	pi.registerCommand("sandbox", {
		description: "Show (or self-test) the local sandbox policy",
		handler: async (args, ctx) => {
			sessionCtx = ctx;
			await refresh();
			if (!enabled) return ctx.ui.notify("local-sandbox is disabled", "warning");
			if (args.trim() === "test") {
				const results = await selfTest();
				return ctx.ui.notify(results.join("\n"), results.some((x) => x.startsWith("FAIL")) ? "error" : "info");
			}
			const ports =
				cfg.network.denyPorts.length > 0 ? `; denied ports ${cfg.network.denyPorts.join(",")}` : "";
			const profileLabel = layer1
				? `${backend!.label} — layer 1 ON${profilePaths[primaryNetwork(networkMode)] ? ` (${profilePaths[primaryNetwork(networkMode)]})` : ""}`
				: `${backend!.label} — layer 1 OFF (no kernel sandbox; shell commands run with the surrounding OS permissions)`;
			const networkLabel =
				networkMode === "deny"
					? "BLOCKED (all shell network)"
					: networkMode === "ask"
						? `ask before each agent command${
								!layer1
									? " (layer 1 unavailable; commands refused)"
									: available.has("allow")
										? ""
										: " (network-allowed variant unavailable; network denied)"
							}${ports}`
						: networkMode === "proxy"
							? `proxy (ask per HTTP(S) host${layer1 ? "" : "; layer 1 unavailable, commands refused"})${ports}`
							: `allowed${ports}`;
			const denyDomainsLabel = cfg.network.denyDomains.length
				? `${cfg.network.denyDomains.join(", ")} ${
						networkMode === "proxy" ? "(enforced by proxy)" : `(unsupported by ${backend!.label}; ignored)`
					}`
				: "(none)";
			const proxyLabel =
				networkMode === "proxy"
					? `${proxy?.url ?? "starts on the first agent bash command"}${proxy?.unixSocketPath ? ` (unix ${proxy.unixSocketPath})` : ""}`
					: "(not used)";
			const dir = profileDir ?? join(getAgentDir(), PROFILE_DIR_NAME);
			return ctx.ui.notify(
				[
					`backend: ${backend!.label}`,
					`platform: ${process.platform} (${process.arch})`,
					`profile: ${profileLabel}`,
					`proxy: ${proxyLabel}`,
					`project config: ${projectConfigPath ?? "(none found)"}`,
					`network: ${networkLabel}`,
					`denyDomains: ${denyDomainsLabel}`,
					`loopback ports: ${cfg.network.allowLoopbackPorts.join(", ") || "(none)"}${proxy && networkMode === "proxy" ? ` (+ proxy port ${new URL(proxy.url).port})` : ""}`,
					`read denied:  ${cfg.filesystem.denyRead.join(", ") || "(none)"}`,
					`write allowed: ${cfg.filesystem.allowWriteAll ? "(everything)" : cfg.filesystem.allowWrite.join(", ") || "(nothing)"}`,
					`always writable: temp dir (${realPath(tmpdir())})`,
					`write denied: ${cfg.filesystem.denyWrite.join(", ") || "(none)"}`,
					`guardrails write-protected: ${guardPaths(dir, projectConfigPath).join(", ")}`,
					`env stripped: ${cfg.envDeny.join(", ") || "(none)"}`,
					`env allowed (not stripped): ${cfg.envAllow.join(", ") || "(none)"}`,
					`warnings: ${warnings.join("; ") || "(none)"}`,
				].join("\n"),
				"info",
			);
		},
	});

	// ---------- self-test ----------
	async function runSandboxed(
		command: string,
		network: KernelNetwork,
		handle?: NetworkProxy,
	): Promise<{ code: number | null; out: string }> {
		return new Promise((resolve) => {
			let spec: ReturnType<SandboxBackend["wrap"]>;
			try {
				spec = backend!.wrap({
					command,
					cwd,
					shell: "bash",
					network,
					proxy: handle ? { url: handle.url, unixSocketPath: handle.unixSocketPath } : undefined,
				});
			} catch (error) {
				resolve({ code: 1, out: error instanceof Error ? error.message : String(error) });
				return;
			}
			const child = spawn(spec.bin, spec.args, {
				cwd,
				stdio: ["ignore", "pipe", "pipe"],
				env: spec.env ? { ...process.env, ...spec.env } : { ...process.env },
			});
			let out = "";
			let settled = false;
			const finish = (code: number | null) => {
				if (settled) return;
				settled = true;
				clearTimeout(timer);
				spec.cleanup?.();
				resolve({ code, out });
			};
			const timer = setTimeout(() => {
				child.kill("SIGKILL");
				finish(1);
			}, 20000);
			child.stdout?.on("data", (data) => (out += data));
			child.stderr?.on("data", (data) => (out += data));
			child.on("error", () => finish(1));
			child.on("close", (code) => finish(code));
		});
	}

	async function selfTest(): Promise<string[]> {
		const results: string[] = [];
		if (!layer1) {
			results.push(`FAIL  layer 1 unavailable (${backend!.label})`);
			for (const warning of warnings) results.push(`INFO  ${warning}`);
			return results;
		}

		const network: KernelNetwork =
			networkMode === "allow" ? "allow" : networkMode === "proxy" ? "proxy" : "deny";
		const handle = network === "proxy" ? await ensureProxy() : undefined;
		const run = (command: string) => runSandboxed(command, network, handle);

		const tmpProbe = join(tmpdir(), `.pi-sbx-probe-${process.pid}`);
		const p1 = await run(`echo x > ${shellQuote(tmpProbe)} && rm -f ${shellQuote(tmpProbe)}`);
		results.push(`${p1.code === 0 ? "PASS" : "FAIL"}  temp dir write allowed (${tmpProbe})`);

		const outside = join(homedir(), `.pi-sbx-probe-${process.pid}`);
		const outsideOk = cfg.filesystem.allowWriteAll || matchesReal(outside, cfg.filesystem.allowWrite, cwd);
		const p2 = await run(`echo x > ${shellQuote(outside)} && rm -f ${shellQuote(outside)}`);
		results.push(
			`${(p2.code === 0) === outsideOk ? "PASS" : "FAIL"}  write outside allowWrite ${outsideOk ? "allowed" : "blocked"} (${outside})`,
		);

		const denyTarget = cfg.filesystem.denyRead.find((p) => !hasGlob(p));
		if (denyTarget) {
			const target = expand(denyTarget, cwd);
			let probe = target;
			try {
				if (statSync(target).isDirectory()) probe = join(target, ".");
			} catch {
				// Missing path: nothing to read either way.
			}
			const p3 = await run(`test -z "$(head -c1 ${shellQuote(probe)} 2>/dev/null)"`);
			results.push(`${p3.code === 0 ? "PASS" : "FAIL"}  denyRead ${denyTarget} blocked`);
		}

		if (network !== "allow") {
			const p4 = await run(
				"http_proxy= https_proxy= all_proxy= HTTP_PROXY= HTTPS_PROXY= ALL_PROXY= curl --noproxy '*' -s -m 5 -o /dev/null https://example.com",
			);
			results.push(`${p4.code !== 0 ? "PASS" : "FAIL"}  network blocked`);
		}
		return results;
	}
}
