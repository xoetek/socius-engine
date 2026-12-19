/**
 * Safety helpers for the subagents extension:
 *   - fail-closed project-agent trust confirmation;
 *   - byte-capped output truncation;
 *   - Unix-socket approval bridge from headless children to the parent UI.
 *
 * Kept free of Pi host imports so tests can exercise them directly.
 */
import * as fs from "node:fs";
import * as net from "node:net";
import * as os from "node:os";
import * as path from "node:path";

export interface ProjectAgentTrustRequest {
	/** Names of the requested project-local agents. */
	names: string[];
	projectDir: string | null;
	trusted: boolean;
	hasUI: boolean;
	/** `confirmProjectAgents` tool parameter (default true). */
	confirmProjectAgents: boolean;
	confirm?: (title: string, message: string) => Promise<boolean>;
}

export interface ProjectAgentTrustDecision {
	allow: boolean;
	/** User-visible refusal/cancel message when allow is false. */
	text?: string;
}

export async function checkProjectAgentTrust(
	request: ProjectAgentTrustRequest,
): Promise<ProjectAgentTrustDecision> {
	if (request.names.length === 0 || request.trusted) return { allow: true };
	if (!request.hasUI) {
		return {
			allow: false,
			text: `Refused: project-local agents (${request.names.join(", ")}) require an interactive trust confirmation in an untrusted checkout.`,
		};
	}
	if (request.confirmProjectAgents) {
		if (!request.confirm) return { allow: false, text: "Canceled: project-local agents were not approved." };
		const ok = await request.confirm(
			"Run project-local agents?",
			`Agents: ${request.names.join(", ")}\nSource: ${request.projectDir ?? "(unknown)"}\n\nProject agents are repo-controlled. Continue only for repositories you trust.`,
		);
		if (!ok) return { allow: false, text: "Canceled: project-local agents were not approved." };
	}
	return { allow: true };
}

export function truncateBytes(text: string, maxBytes: number): string {
	if (Buffer.byteLength(text, "utf8") <= maxBytes) return text;
	let truncated = text.slice(0, maxBytes);
	while (Buffer.byteLength(truncated, "utf8") > maxBytes) truncated = truncated.slice(0, -1);
	return `${truncated}\n\n[truncated ${Buffer.byteLength(text, "utf8") - Buffer.byteLength(truncated, "utf8")} bytes]`;
}

export interface ApprovalServer {
	socketPath: string;
	close: () => Promise<void>;
}

export interface ApprovalUiContext {
	ui: {
		select(title: string, options: string[]): Promise<string | undefined>;
	};
}

/**
 * Bridge network approvals from a headless child back to the parent UI.
 * The child's sandbox extension connects to this Unix socket and blocks on a
 * decision before running the command. Prompts are serialized.
 */
export async function createApprovalServer(ctx: ApprovalUiContext): Promise<ApprovalServer> {
	const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "pi-net-approval-"));
	const socketPath = path.join(dir, "approval.sock");
	const sockets = new Set<net.Socket>();
	let closed = false;
	const decisions = new Map<string, "allow" | "deny">();
	let queue: Promise<unknown> = Promise.resolve();

	const ask = (request: Record<string, unknown>): Promise<string> => {
		const run = queue.then(async () => {
			if (closed) return "deny";
			const key = typeof request.key === "string" && request.key ? request.key : "command";
			const cached = decisions.get(key);
			if (cached) return cached === "allow" ? "allow-session" : "deny-session";
			const clean = (value: string) =>
				value.replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim().slice(0, 600);
			const agentName = clean(typeof request.agent === "string" ? request.agent : "");
			const agent = agentName && agentName !== "main" ? `Subagent: ${agentName}\n` : "";
			const command = clean(String(request.command ?? ""));
			const cwd = clean(typeof request.cwd === "string" ? request.cwd : "");
			const choice = await ctx.ui.select(
				`Network access requested\n${agent}CWD: ${cwd}\n$ ${command}`,
				["Allow once", "Allow for session", "Deny", "Deny for session"],
			);
			if (choice === "Allow once") return "allow";
			if (choice === "Allow for session") {
				decisions.set(key, "allow");
				return "allow-session";
			}
			if (choice === "Deny for session") {
				decisions.set(key, "deny");
				return "deny-session";
			}
			return "deny";
		});
		queue = run.then(
			() => undefined,
			() => undefined,
		);
		return run;
	};

	const server = net.createServer((socket) => {
		sockets.add(socket);
		socket.on("close", () => sockets.delete(socket));
		socket.on("error", () => {});
		let buffer = "";
		socket.on("data", (chunk) => {
			buffer += chunk.toString();
			let newline = buffer.indexOf("\n");
			while (newline !== -1) {
				const line = buffer.slice(0, newline);
				buffer = buffer.slice(newline + 1);
				let request: Record<string, unknown> = {};
				try {
					const parsed = JSON.parse(line);
					if (parsed && typeof parsed === "object") request = parsed as Record<string, unknown>;
				} catch {
					request = {};
				}
				void ask(request).then((decision) => {
					if (!socket.destroyed) socket.write(`${JSON.stringify({ decision })}\n`);
				});
				newline = buffer.indexOf("\n");
			}
		});
	});

	try {
		await new Promise<void>((resolve, reject) => {
			server.once("error", reject);
			server.listen(socketPath, () => resolve());
		});
	} catch (error) {
		try {
			fs.rmSync(dir, { recursive: true, force: true });
		} catch {
			// best effort
		}
		throw error;
	}
	try {
		fs.chmodSync(socketPath, 0o600);
	} catch {
		// best effort on filesystems without Unix permissions
	}

	return {
		socketPath,
		close: async () => {
			closed = true;
			for (const socket of sockets) socket.destroy();
			await new Promise<void>((resolve) => server.close(() => resolve()));
			try {
				fs.rmSync(dir, { recursive: true, force: true });
			} catch {
				// best effort
			}
		},
	};
}

export interface AbortableProcess {
	kill(signal: NodeJS.Signals): boolean;
	exitCode: number | null;
	signalCode: NodeJS.Signals | null;
}

export interface AbortWiringOptions {
	graceMs?: number;
	onAbort?: () => void;
}

/**
 * Terminate a child process when an AbortSignal fires: SIGTERM first, then SIGKILL
 * after a grace period if the child has not exited. Returns a cleanup function that
 * removes the listener when the process closes normally (prevents listener leaks on
 * long-lived parent signals).
 */
export function wireAbortSignal(
	signal: AbortSignal | undefined,
	proc: AbortableProcess,
	options: AbortWiringOptions = {},
): () => void {
	if (!signal) return () => {};
	const graceMs = options.graceMs ?? 3000;
	const kill = () => {
		options.onAbort?.();
		proc.kill("SIGTERM");
		const timer = setTimeout(() => {
			if (proc.exitCode === null && proc.signalCode === null) proc.kill("SIGKILL");
		}, graceMs);
		timer.unref?.();
	};
	if (signal.aborted) {
		kill();
		return () => {};
	}
	signal.addEventListener("abort", kill, { once: true });
	return () => signal.removeEventListener("abort", kill);
}
