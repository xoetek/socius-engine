/**
 * The contract between the local-sandbox extension and its OS backends.
 *
 * A backend owns the *kernel* layer (layer 1): it turns a `SandboxPolicy` into
 * a command that the operating system confines. Everything that can be decided
 * without the kernel — approval prompts, the HTTP(S) proxy, tool path checks —
 * lives in `index.ts` and is shared by every platform.
 */

export type KernelNetwork = "allow" | "deny" | "proxy";

export type BackendPreference = "auto" | "seatbelt" | "bubblewrap" | "none";

/** Directory under the agent dir that holds generated profiles and proxy sockets. */
export const PROFILE_DIR_NAME = "sandbox";

export interface SandboxPolicy {
	/** Directory pi was started in; relative config paths resolve from here. */
	cwd: string;
	/** `~/.pi/agent` — the extension directory is guarded from shell writes. */
	agentDir: string;
	/** Scratch directory for generated profiles/sockets (guarded, one per process). */
	profileDir: string;
	/** Resolved temp directory; always writable inside the sandbox. */
	tmpdir: string;
	allowWriteAll: boolean;
	/** Raw config values; backends expand them and skip glob patterns. */
	allowWrite: string[];
	denyWrite: string[];
	denyRead: string[];
	/** Absolute literal paths that shell commands must not rewrite (policy + extension source). */
	guardPaths: string[];
	denyPorts: number[];
	/** Loopback TCP ports reachable in proxy mode (the proxy port is appended at runtime). */
	allowLoopbackPorts: number[];
	/** Unix-domain socket paths reachable in proxy mode (expanded and symlink-resolved by backends). */
	allowUnixSockets: string[];
}

export interface WrapRequest {
	/** Shell command, already prefixed with any `unset` statements. */
	command: string;
	cwd: string;
	/** Shell to run the command with (`bash` for pi's bash tool). */
	shell: string;
	network: KernelNetwork;
	/** Present when network === "proxy". */
	proxy?: { url: string; unixSocketPath?: string };
}

export interface WrapResult {
	bin: string;
	args: string[];
	/** Extra environment for the child (e.g. proxy variables for Seatbelt). */
	env?: NodeJS.ProcessEnv;
	/** Run once the child exits or fails to spawn (e.g. remove bwrap placeholders). */
	cleanup?: () => void;
}

export interface PrepareResult {
	/** True when at least one requested network variant could be armed. */
	ok: boolean;
	warnings: string[];
	/** Network variants this backend successfully prepared for this session. */
	available: Set<KernelNetwork>;
	/** Generated policy files per variant, when the backend uses files (Seatbelt). */
	profilePaths?: Partial<Record<KernelNetwork, string>>;
}

export interface BackendCapabilities {
	filesystem: boolean;
	network: boolean;
	/** Can deny outbound ports at the kernel level (Seatbelt; bubblewrap cannot). */
	portFilter: boolean;
	/** Can run the per-destination approval proxy. */
	proxy: boolean;
}

export interface SandboxBackend {
	readonly id: "seatbelt" | "bubblewrap" | "none";
	readonly label: string;
	readonly capabilities: BackendCapabilities;
	/** False when the backend does not belong on this OS. */
	readonly supported: boolean;
	/** Arm the kernel layer. Called on every policy refresh. */
	prepare(policy: SandboxPolicy, networks: KernelNetwork[]): PrepareResult;
	/** Build the argv/env that runs `request.command` inside the kernel sandbox. */
	wrap(request: WrapRequest): WrapResult;
	/** Release session-scoped resources. */
	dispose(): void;
}
