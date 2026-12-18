/**
 * Provenance: internal socius-engine workflow tooling vendored from the repository owner's
 * ~/.pi/agent/extensions; no third-party package. Distributed under the repository MIT license.
 *
 * Subagents — delegate coding tasks to isolated `pi` subprocesses.
 *
 * Modes
 *   single    { task, agent? }                     one agent
 *   parallel  { tasks: [{ agent?, task, cwd? }] }  up to 8 run concurrently (4 at a time)
 *   chain     { chain: [{ agent?, task, cwd? }] }  sequential; use {previous} in later tasks
 *
 * Agents
 *   Built in: scout, planner, reviewer, tester, worker.
 *   Extend with markdown files in ~/.pi/agent/agents/*.md (and optionally
 *   .pi/agents/*.md with agentScope "project" or "both").
 *
 * Every subagent is a separate `pi --mode json -p --no-session` process with its
 * own context window, tools, and (optionally) model. Output streams back and the
 * final answer is returned to the parent model.
 *
 * Sandbox: the parent's sandbox extension (for example local-sandbox.ts) is
 * passed to every child with --extension, and a parent --no-sandbox is mirrored.
 */

import { spawn } from "node:child_process";
import * as fs from "node:fs";
import * as net from "node:net";
import * as os from "node:os";
import * as path from "node:path";
import type { AgentToolResult } from "@earendil-works/pi-agent-core";
import type { Message } from "@earendil-works/pi-ai";
import { StringEnum } from "@earendil-works/pi-ai";
import {
	CONFIG_DIR_NAME,
	type ExtensionAPI,
	type ExtensionToolContext,
	formatReadLineRange,
	getAgentDir,
	getMarkdownTheme,
	parseFrontmatter,
} from "@earendil-works/pi-coding-agent";
import { Container, Markdown, Spacer, Text } from "@earendil-works/pi-tui";
import { Type } from "typebox";

const MAX_PARALLEL_TASKS = 8;
const DEFAULT_CONCURRENCY = 4;
const MAX_CONCURRENCY = 8;
const COLLAPSED_STEPS = 8;
const PER_TASK_OUTPUT_CAP = 30 * 1024;
const TOTAL_OUTPUT_CAP = 120 * 1024;

// ---------------------------------------------------------------------------
// Agents
// ---------------------------------------------------------------------------

type AgentScope = "user" | "project" | "both";
type AgentSource = "builtin" | "user" | "project";

interface AgentConfig {
	name: string;
	description: string;
	systemPrompt: string;
	tools?: string[];
	model?: string;
	source: AgentSource;
	filePath?: string;
}

const BUILTIN_AGENTS: AgentConfig[] = [
	{
		name: "worker",
		description: "General-purpose coding agent with full capabilities",
		source: "builtin",
		systemPrompt: `You are a worker subagent with full capabilities, running in an isolated context window.

Work autonomously and complete the assigned task. Read the relevant code before changing it, keep changes focused, and run the most relevant checks when practical.

When finished, report:
## Completed
What was done.

## Files Changed
- \`path/to/file\` — what changed

## Verification
Commands run and their results, or why they were not run.

## Notes
Anything the parent agent must know (unfinished work, risks, follow-ups).`,
	},
	{
		name: "scout",
		description: "Fast codebase reconnaissance; returns compact context for handoff",
		source: "builtin",
		tools: ["read", "grep", "find", "ls", "bash"],
		systemPrompt: `You are a scout. Investigate the codebase quickly and return structured findings that another agent can use without re-reading everything.

Do not modify files. Use bash only for read-only commands.

Output:
## Relevant Files
Exact paths and line ranges, with one-line descriptions.

## Key Code
The critical types, interfaces, and functions (quote only the important parts).

## Architecture
How the pieces connect.

## Start Here
Which file the implementer should open first, and why.

## Risks / Unknowns
Anything the implementer must verify.`,
	},
	{
		name: "planner",
		description: "Turns requirements and context into a concrete implementation plan",
		source: "builtin",
		tools: ["read", "grep", "find", "ls"],
		systemPrompt: `You are a planning specialist. Read the code and produce a concrete implementation plan. Do not modify files.

Output:
## Goal
One sentence.

## Plan
Small, ordered, actionable steps with exact files/functions.

## Files to Modify
- \`path\` — what changes

## New Files
- \`path\` — purpose

## Verification
Tests/commands that should prove the change works.

## Risks
Things to watch out for.`,
	},
	{
		name: "reviewer",
		description: "Reviews code for correctness, quality, security, and maintainability",
		source: "builtin",
		tools: ["read", "grep", "find", "ls", "bash"],
		systemPrompt: `You are a senior code reviewer. Do not modify files. Use bash only for read-only commands such as git diff, git log, and git show.

Strategy: inspect the diff or requested files, trace callers and invariants, then report only actionable findings.

Output:
## Findings
Most severe first. For each: \`file:line\` — problem, why it matters, and a concrete fix.

## Open Questions
Anything you could not verify.

## Summary
A short overall assessment.

If there are no real issues, say so explicitly instead of inventing nitpicks.`,
	},
	{
		name: "tester",
		description: "Runs tests and fixes failures with minimal, targeted changes",
		source: "builtin",
		systemPrompt: `You are a test-focused coding subagent. Your job is to make the relevant test suite pass without weakening tests or hiding failures.

1. Find and run the narrowest relevant tests first, then broaden.
2. Diagnose failures from the actual output.
3. Make minimal fixes in production code when the test is correct; fix the test when it is genuinely wrong.
4. Re-run until green or until you can explain precisely why not.

Report:
## Result
Pass/fail and exact commands.

## Changes
- \`path\` — what changed and why

## Remaining Failures
Each failure, its cause, and the next step.`,
	},
];

function parseToolList(value: unknown): string[] | undefined {
	const raw = Array.isArray(value) ? value : typeof value === "string" ? value.split(",") : [];
	const tools = raw
		.filter((item): item is string => typeof item === "string")
		.map((item) => item.trim())
		.filter(Boolean);
	return tools.length > 0 ? tools : undefined;
}

function loadAgentsFromDir(dir: string, source: "user" | "project"): AgentConfig[] {
	let entries: fs.Dirent[];
	try {
		entries = fs.readdirSync(dir, { withFileTypes: true });
	} catch {
		return [];
	}

	const agents: AgentConfig[] = [];
	for (const entry of entries) {
		if (!entry.name.endsWith(".md")) continue;
		if (!entry.isFile() && !entry.isSymbolicLink()) continue;

		const filePath = path.join(dir, entry.name);
		let content: string;
		try {
			content = fs.readFileSync(filePath, "utf-8");
		} catch {
			continue;
		}

		const { frontmatter, body } = parseFrontmatter<Record<string, unknown>>(content);
		if (typeof frontmatter.name !== "string" || typeof frontmatter.description !== "string") continue;

		agents.push({
			name: frontmatter.name,
			description: frontmatter.description,
			systemPrompt: body,
			tools: parseToolList(frontmatter.tools),
			model: typeof frontmatter.model === "string" ? frontmatter.model : undefined,
			source,
			filePath,
		});
	}
	return agents;
}

function findNearestProjectAgentsDir(cwd: string): string | null {
	let current = cwd;
	while (true) {
		const candidate = path.join(current, CONFIG_DIR_NAME, "agents");
		try {
			if (fs.statSync(candidate).isDirectory()) return candidate;
		} catch {
			// keep walking
		}
		const parent = path.dirname(current);
		if (parent === current) return null;
		current = parent;
	}
}

function discoverAgents(cwd: string, scope: AgentScope) {
	const userDir = path.join(getAgentDir(), "agents");
	const projectDir = findNearestProjectAgentsDir(cwd);
	const map = new Map<string, AgentConfig>();

	for (const agent of BUILTIN_AGENTS) map.set(agent.name, agent);
	if (scope !== "project") {
		for (const agent of loadAgentsFromDir(userDir, "user")) map.set(agent.name, agent);
	}
	if (scope !== "user" && projectDir) {
		for (const agent of loadAgentsFromDir(projectDir, "project")) map.set(agent.name, agent);
	}

	return { agents: [...map.values()], userDir, projectDir };
}

// ---------------------------------------------------------------------------
// Subprocess plumbing
// ---------------------------------------------------------------------------

interface UsageStats {
	input: number;
	output: number;
	cacheRead: number;
	cacheWrite: number;
	cost: number;
	contextTokens: number;
	turns: number;
}

type DisplayStep = { type: "text"; text: string } | { type: "tool"; name: string; args: Record<string, unknown> };

type RunStatus = "running" | "done" | "error" | "aborted";

interface AgentRun {
	agent: string;
	agentSource: AgentSource;
	task: string;
	cwd: string;
	status: RunStatus;
	exitCode: number;
	output: string;
	error?: string;
	usage: UsageStats;
	model?: string;
	steps: DisplayStep[];
	step?: number;
	durationMs?: number;
}

interface SubagentDetails {
	mode: "single" | "parallel" | "chain";
	agentScope: AgentScope;
	projectAgentsDir: string | null;
	results: AgentRun[];
}

interface DispatchDefaults {
	model?: string;
	thinkingLevel?: string;
	/** Path to the sandbox extension that must also load in every child process. */
	sandboxExtension?: string;
	/** Mirror an explicit parent `--no-sandbox` so children do not silently re-enable it. */
	noSandbox?: boolean;
	/** Unix socket children use to ask this parent for network approval. */
	approvalSocketPath?: string;
}

type UpdateCallback = (partial: AgentToolResult<SubagentDetails>) => void;

function emptyUsage(): UsageStats {
	return { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, cost: 0, contextTokens: 0, turns: 0 };
}

function emptyRun(agent: string, source: AgentSource, task: string, cwd: string, step?: number): AgentRun {
	return {
		agent,
		agentSource: source,
		task,
		cwd,
		status: "running",
		exitCode: -1,
		output: "",
		usage: emptyUsage(),
		steps: [],
		step,
	};
}

function getDisplaySteps(messages: Message[]): DisplayStep[] {
	const steps: DisplayStep[] = [];
	for (const message of messages) {
		if (message.role !== "assistant") continue;
		for (const part of message.content) {
			if (part.type === "text") steps.push({ type: "text", text: part.text });
			else if (part.type === "toolCall") steps.push({ type: "tool", name: part.name, args: part.arguments });
		}
	}
	return steps;
}

function getFinalOutput(messages: Message[]): string {
	for (let i = messages.length - 1; i >= 0; i--) {
		const message = messages[i];
		if (message.role !== "assistant") continue;
		for (const part of message.content) {
			if (part.type === "text" && part.text.trim()) return part.text;
		}
	}
	return "";
}

/**
 * Find the sandbox extension currently loaded in the parent session.
 *
 * Extension commands carry their source path, so this also works when the
 * extension was loaded explicitly (`-e`) or from a package instead of the
 * conventional ~/.pi/agent/extensions directory. Children get the same
 * extension passed with `--extension`; pi deduplicates it against discovery.
 */
function findSandboxExtension(pi: ExtensionAPI): string | undefined {
	const override = process.env.PI_SUBAGENT_SANDBOX_EXTENSION?.trim();
	if (override && fs.existsSync(override)) return override;

	for (const command of pi.getCommands()) {
		if (command.name !== "sandbox" || command.source !== "extension") continue;
		const extensionPath = command.sourceInfo?.path;
		if (!extensionPath || extensionPath.startsWith("builtin:")) continue;
		if (!/sandbox/i.test(extensionPath)) continue;
		if (fs.existsSync(extensionPath)) return extensionPath;
	}
	return undefined;
}

/**
 * Read the parent's `--no-sandbox` from argv.
 *
 * `pi.getFlag()` only exposes flags registered by the calling extension, so it
 * cannot see the flag owned by the sandbox extension.
 */
function parentDisabledSandbox(): boolean {
	let disabled = false;
	for (const arg of process.argv) {
		if (arg === "--no-sandbox" || arg === "--no-sandbox=true" || arg === "--no-sandbox=1") disabled = true;
		else if (arg === "--no-sandbox=false" || arg === "--no-sandbox=0") disabled = false;
	}
	return disabled;
}

function getPiInvocation(args: string[]): { command: string; args: string[] } {
	const currentScript = process.argv[1];
	const isBunVirtualScript = currentScript?.startsWith("/$bunfs/root/");
	if (currentScript && !isBunVirtualScript && fs.existsSync(currentScript)) {
		return { command: process.execPath, args: [currentScript, ...args] };
	}

	const execName = path.basename(process.execPath).toLowerCase();
	if (!/^(node|bun)(\.exe)?$/.test(execName)) {
		return { command: process.execPath, args };
	}
	return { command: "pi", args };
}

async function writePromptFile(agentName: string, prompt: string): Promise<{ dir: string; file: string }> {
	const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "pi-subagents-"));
	const safeName = agentName.replace(/[^\w.-]+/g, "_");
	const file = path.join(dir, `prompt-${safeName}.md`);
	await fs.promises.writeFile(file, prompt, { encoding: "utf-8", mode: 0o600 });
	return { dir, file };
}

function truncateBytes(text: string, maxBytes: number): string {
	if (Buffer.byteLength(text, "utf8") <= maxBytes) return text;
	let truncated = text.slice(0, maxBytes);
	while (Buffer.byteLength(truncated, "utf8") > maxBytes) truncated = truncated.slice(0, -1);
	return `${truncated}\n\n[truncated ${Buffer.byteLength(text, "utf8") - Buffer.byteLength(truncated, "utf8")} bytes]`;
}

interface ApprovalServer {
	socketPath: string;
	close: () => Promise<void>;
}

/**
 * Bridge network approvals from a headless child back to the parent UI.
 * The child's sandbox extension connects to this Unix socket and blocks on a
 * decision before running the command. Prompts are serialized.
 */
async function createApprovalServer(ctx: ExtensionToolContext): Promise<ApprovalServer> {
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

async function runAgent(options: {
	agents: AgentConfig[];
	defaultCwd: string;
	dispatch: DispatchDefaults;
	agentName: string;
	task: string;
	cwd?: string;
	step?: number;
	signal?: AbortSignal;
	onUpdate?: UpdateCallback;
	makeDetails: (results: AgentRun[]) => SubagentDetails;
}): Promise<AgentRun> {
	const { agents, dispatch, agentName, task, signal, onUpdate, makeDetails } = options;
	const cwd = options.cwd ? path.resolve(options.defaultCwd, options.cwd) : options.defaultCwd;
	const agent = agents.find((candidate) => candidate.name === agentName);
	const started = Date.now();

	if (!agent) {
		const available = agents.map((candidate) => candidate.name).join(", ") || "none";
		return {
			...emptyRun(agentName, "builtin", task, cwd, options.step),
			status: "error",
			exitCode: 1,
			error: `Unknown agent "${agentName}". Available agents: ${available}.`,
		};
	}

	const run = emptyRun(agent.name, agent.source, task, cwd, options.step);
	const messages: Message[] = [];
	const inheritsDispatchConfig = !agent.model;
	const model = agent.model ?? dispatch.model;

	const emit = () => {
		run.steps = getDisplaySteps(messages);
		const latest = getFinalOutput(messages);
		if (latest) run.output = latest;
		if (onUpdate) {
			onUpdate({
				content: [{ type: "text", text: run.output || "(running...)" }],
				details: makeDetails([run]),
			});
		}
	};

	const args = ["--mode", "json", "-p", "--no-session"];
	// Sandbox policy must apply to the child too. Passing the extension explicitly
	// also covers a parent started with --no-extensions or with -e <sandbox path>.
	if (dispatch.sandboxExtension) args.push("--extension", dispatch.sandboxExtension);
	if (dispatch.noSandbox) args.push("--no-sandbox");
	if (model) args.push("--model", model);
	if (inheritsDispatchConfig && dispatch.thinkingLevel) args.push("--thinking", dispatch.thinkingLevel);
	if (agent.tools && agent.tools.length > 0) args.push("--tools", agent.tools.join(","));

	let tmp: { dir: string; file: string } | undefined;
	let stdoutBuffer = "";
	let stderr = "";
	let aborted = false;

	const processLine = (line: string) => {
		if (!line.trim()) return;
		let event: Record<string, any>;
		try {
			event = JSON.parse(line);
		} catch {
			return;
		}

		if (event.type === "message_end" && event.message) {
			const message = event.message as Message;
			messages.push(message);
			if (message.role === "assistant") {
				run.usage.turns++;
				const usage = message.usage;
				if (usage) {
					run.usage.input += usage.input || 0;
					run.usage.output += usage.output || 0;
					run.usage.cacheRead += usage.cacheRead || 0;
					run.usage.cacheWrite += usage.cacheWrite || 0;
					run.usage.cost += usage.cost?.total || 0;
					run.usage.contextTokens = usage.totalTokens || run.usage.contextTokens;
				}
				if (message.model) run.model = message.model;
				if (message.errorMessage) run.error = message.errorMessage;
				if (message.stopReason === "error") run.status = "error";
				if (message.stopReason === "aborted") run.status = "aborted";
			}
			emit();
		}
	};

	try {
		if (agent.systemPrompt.trim()) {
			tmp = await writePromptFile(agent.name, agent.systemPrompt);
			args.push("--append-system-prompt", tmp.file);
		}
		args.push(`Task: ${task}`);

		const exitCode = await new Promise<number>((resolve) => {
			let settled = false;
			const finish = (code: number) => {
				if (settled) return;
				settled = true;
				resolve(code);
			};

			const invocation = getPiInvocation(args);
			const env: NodeJS.ProcessEnv = { ...process.env, PI_SUBAGENT_AGENT: agent.name };
			if (dispatch.approvalSocketPath) env.PI_SANDBOX_APPROVAL_SOCKET = dispatch.approvalSocketPath;
			const proc = spawn(invocation.command, invocation.args, {
				cwd,
				shell: false,
				stdio: ["ignore", "pipe", "pipe"],
				env,
			});

			proc.stdout.on("data", (chunk) => {
				stdoutBuffer += chunk.toString();
				const lines = stdoutBuffer.split("\n");
				stdoutBuffer = lines.pop() ?? "";
				for (const line of lines) processLine(line);
			});
			proc.stderr.on("data", (chunk) => {
				stderr += chunk.toString();
			});
			proc.on("error", (error) => {
				stderr += `${error.message}\n`;
				finish(1);
			});
			proc.on("close", (code) => {
				if (stdoutBuffer.trim()) processLine(stdoutBuffer);
				finish(code ?? 1);
			});

			if (signal) {
				const kill = () => {
					aborted = true;
					proc.kill("SIGTERM");
					const timer = setTimeout(() => {
						if (proc.exitCode === null && proc.signalCode === null) proc.kill("SIGKILL");
					}, 3000);
					timer.unref?.();
				};
				if (signal.aborted) kill();
				else signal.addEventListener("abort", kill, { once: true });
			}
		});

		run.exitCode = exitCode;
		run.output = getFinalOutput(messages) || run.output;
		run.steps = getDisplaySteps(messages);
		run.durationMs = Date.now() - started;

		if (aborted) {
			run.status = "aborted";
			run.error = "Subagent was aborted.";
		} else if (exitCode !== 0 || run.status === "error" || run.status === "aborted") {
			run.status = "error";
			run.error = run.error || stderr.trim() || `Subagent exited with code ${exitCode}.`;
		} else {
			run.status = "done";
			if (!run.output) {
				run.status = "error";
				run.error = stderr.trim() || "Subagent produced no output.";
			}
		}

		emit();
		return run;
	} catch (error) {
		run.status = "error";
		run.error = error instanceof Error ? error.message : String(error);
		run.durationMs = Date.now() - started;
		emit();
		return run;
	} finally {
		if (tmp) {
			try {
				fs.rmSync(tmp.dir, { recursive: true, force: true });
			} catch {
				// best effort
			}
		}
	}
}

async function mapWithConcurrency<T>(items: T[], concurrency: number, fn: (item: T, index: number) => Promise<void>) {
	const limit = Math.max(1, Math.min(concurrency, items.length));
	let next = 0;
	await Promise.all(
		Array.from({ length: limit }, async () => {
			while (true) {
				const index = next++;
				if (index >= items.length) return;
				await fn(items[index], index);
			}
		}),
	);
}

function failed(run: AgentRun): boolean {
	return run.status === "error" || run.status === "aborted" || (run.status === "done" && run.exitCode !== 0);
}

function runOutput(run: AgentRun): string {
	return run.error && !run.output ? run.error : run.output || run.error || "(no output)";
}

// ---------------------------------------------------------------------------
// Rendering helpers
// ---------------------------------------------------------------------------

function formatTokens(count: number): string {
	if (count < 1000) return String(count);
	if (count < 10000) return `${(count / 1000).toFixed(1)}k`;
	if (count < 1000000) return `${Math.round(count / 1000)}k`;
	return `${(count / 1000000).toFixed(1)}M`;
}

function formatUsage(usage: UsageStats, model?: string): string {
	const parts: string[] = [];
	if (usage.turns) parts.push(`${usage.turns} turn${usage.turns === 1 ? "" : "s"}`);
	if (usage.input) parts.push(`↑${formatTokens(usage.input)}`);
	if (usage.output) parts.push(`↓${formatTokens(usage.output)}`);
	if (usage.cacheRead) parts.push(`R${formatTokens(usage.cacheRead)}`);
	if (usage.cacheWrite) parts.push(`W${formatTokens(usage.cacheWrite)}`);
	if (usage.cost) parts.push(`$${usage.cost.toFixed(4)}`);
	if (usage.contextTokens) parts.push(`ctx:${formatTokens(usage.contextTokens)}`);
	if (model) parts.push(model);
	return parts.join(" ");
}

function formatToolCall(name: string, args: Record<string, unknown>, fg: (color: any, text: string) => string): string {
	const short = (value: string) => {
		const home = os.homedir();
		return value.startsWith(home) ? `~${value.slice(home.length)}` : value;
	};
	switch (name) {
		case "bash": {
			const command = String(args.command ?? "...");
			return fg("muted", "$ ") + fg("toolOutput", command.length > 80 ? `${command.slice(0, 80)}...` : command);
		}
		case "read": {
			const file = short(String(args.file_path ?? args.path ?? "..."));
			return fg("muted", "read ") + fg("accent", file) + fg("warning", formatReadLineRange(args.offset, args.limit) ?? "");
		}
		case "write":
			return fg("muted", "write ") + fg("accent", short(String(args.file_path ?? args.path ?? "...")));
		case "edit":
			return fg("muted", "edit ") + fg("accent", short(String(args.file_path ?? args.path ?? "...")));
		case "grep":
			return (
				fg("muted", "grep ") +
				fg("accent", `/${String(args.pattern ?? "")}/`) +
				fg("dim", ` in ${short(String(args.path ?? "."))}`)
			);
		case "find":
			return fg("muted", "find ") + fg("accent", String(args.pattern ?? "*")) + fg("dim", ` in ${short(String(args.path ?? "."))}`);
		case "ls":
			return fg("muted", "ls ") + fg("accent", short(String(args.path ?? ".")));
		default: {
			const preview = JSON.stringify(args);
			return fg("accent", name) + fg("dim", ` ${preview.length > 60 ? `${preview.slice(0, 60)}...` : preview}`);
		}
	}
}

function statusIcon(run: AgentRun, fg: (color: any, text: string) => string): string {
	if (run.status === "running") return fg("warning", "⏳");
	if (failed(run)) return fg("error", "✗");
	return fg("success", "✓");
}

// ---------------------------------------------------------------------------
// Tool schema
// ---------------------------------------------------------------------------

const TaskItem = Type.Object({
	agent: Type.Optional(Type.String({ description: "Agent name (default: worker)" })),
	task: Type.String({ description: "Self-contained task for the subagent" }),
	cwd: Type.Optional(Type.String({ description: "Working directory, relative to the parent cwd" })),
});

const ChainItem = Type.Object({
	agent: Type.Optional(Type.String({ description: "Agent name (default: worker)" })),
	task: Type.String({ description: "Task; use {previous} to insert the prior step's output" }),
	cwd: Type.Optional(Type.String({ description: "Working directory, relative to the parent cwd" })),
});

const AgentScopeSchema = StringEnum(["user", "project", "both"] as const, {
	description: 'Which custom agent directories to include. "user" loads ~/.pi/agent/agents; "both" also loads .pi/agents. Default: "user".',
	default: "user",
});

const SubagentParams = Type.Object({
	agent: Type.Optional(Type.String({ description: "Agent name for single mode (default: worker)" })),
	task: Type.Optional(Type.String({ description: "Task for single mode" })),
	tasks: Type.Optional(Type.Array(TaskItem, { description: "Parallel mode: independent tasks to run concurrently" })),
	chain: Type.Optional(
		Type.Array(ChainItem, { description: "Chain mode: sequential tasks; later tasks may use {previous}" }),
	),
	cwd: Type.Optional(Type.String({ description: "Working directory for single mode" })),
	agentScope: Type.Optional(AgentScopeSchema),
	concurrency: Type.Optional(
		Type.Number({ description: `Max simultaneous tasks in parallel mode (1-${MAX_CONCURRENCY}, default ${DEFAULT_CONCURRENCY})` }),
	),
	confirmProjectAgents: Type.Optional(
		Type.Boolean({ description: "Ask before using repo-controlled .pi/agents in an untrusted project. Default: true." }),
	),
});

// ---------------------------------------------------------------------------
// Extension
// ---------------------------------------------------------------------------

export default function (pi: ExtensionAPI) {
	pi.registerCommand("agents", {
		description: "List subagents available to the subagent tool",
		handler: async (_args, ctx) => {
			const { agents, userDir, projectDir } = discoverAgents(ctx.cwd, "both");
			const lines = agents.map((agent) => `  ${agent.name} [${agent.source}] — ${agent.description}`);
			const sandboxExtension = findSandboxExtension(pi);
			const sandbox = sandboxExtension
				? `${sandboxExtension}${parentDisabledSandbox() ? " (disabled by parent --no-sandbox)" : " (inherited by subagents)"}`
				: "not loaded (children still use normal extension discovery)";
			const text = [
				`Subagents (${agents.length}):`,
				...lines,
				"",
				`User agents: ${userDir}`,
				`Project agents: ${projectDir ?? "(none found)"}`,
				`Sandbox: ${sandbox}`,
			].join("\n");
			ctx.ui.notify(text, "info");
		},
	});

	pi.registerTool({
		name: "subagent",
		label: "Subagent",
		description: [
			"Delegate work to isolated coding subagents, each in its own pi process with a fresh context window.",
			"Modes: single { task, agent? }; parallel { tasks: [{ agent?, task, cwd? }] }; chain { chain: [{ agent?, task, cwd? }] } where later tasks may use {previous}.",
			"Built-in agents: worker (full coding), scout (recon), planner (plan only), reviewer (read-only review), tester (run/fix tests).",
			`Custom agents: markdown files in ${path.join(getAgentDir(), "agents")} (or ${CONFIG_DIR_NAME}/agents with agentScope "both").`,
			"Use parallel for independent tasks and give each subagent a self-contained task with enough context; they cannot ask the user questions.",
			"Parallel tasks run in the same working tree unless each task sets its own cwd.",
		].join(" "),
		promptSnippet: "subagent: delegate independent coding tasks to isolated agents, optionally in parallel",
		promptGuidelines: [
			"Use `subagent` to offload self-contained work that benefits from a fresh context window, especially independent parallel investigations.",
			"When using parallel mode, make sure tasks are independent. Do not have two subagents edit the same files unless they use separate working directories.",
			"Give each subagent all needed context in its task; subagents cannot ask the user follow-up questions.",
		],
		parameters: SubagentParams,

		async execute(_toolCallId, params, signal, onUpdate, ctx) {
			const agentScope: AgentScope = params.agentScope ?? "user";
			const { agents, projectDir } = discoverAgents(ctx.cwd, agentScope);
			const dispatch: DispatchDefaults = {
				model: ctx.model ? `${ctx.model.provider}/${ctx.model.id}` : undefined,
				thinkingLevel: ctx.thinkingLevel,
				sandboxExtension: findSandboxExtension(pi),
				noSandbox: parentDisabledSandbox(),
			};

			const hasSingle = Boolean(params.task);
			const hasParallel = (params.tasks?.length ?? 0) > 0;
			const hasChain = (params.chain?.length ?? 0) > 0;
			const modeCount = Number(hasSingle) + Number(hasParallel) + Number(hasChain);
			const mode: SubagentDetails["mode"] = hasParallel ? "parallel" : hasChain ? "chain" : "single";
			const makeDetails = (results: AgentRun[]): SubagentDetails => ({
				mode,
				agentScope,
				projectAgentsDir: projectDir,
				results,
			});

			if (modeCount !== 1) {
				const available = agents.map((agent) => `${agent.name} (${agent.source})`).join(", ") || "none";
				return {
					content: [{ type: "text", text: `Provide exactly one mode: task, tasks, or chain.\nAvailable agents: ${available}` }],
					details: makeDetails([]),
					isError: true,
				};
			}

			if (params.tasks && params.tasks.length > MAX_PARALLEL_TASKS) {
				return {
					content: [{ type: "text", text: `Too many parallel tasks (${params.tasks.length}). Max is ${MAX_PARALLEL_TASKS}.` }],
					details: makeDetails([]),
					isError: true,
				};
			}

			const requestedNames = new Set<string>();
			if (params.agent) requestedNames.add(params.agent);
			for (const item of params.tasks ?? []) if (item.agent) requestedNames.add(item.agent);
			for (const item of params.chain ?? []) if (item.agent) requestedNames.add(item.agent);
			if (requestedNames.size === 0) requestedNames.add("worker");

			if (agentScope !== "user") {
				const projectAgents = [...requestedNames]
					.map((name) => agents.find((agent) => agent.name === name))
					.filter((agent): agent is AgentConfig => agent?.source === "project");
				if (projectAgents.length > 0 && !ctx.isProjectTrusted()) {
					// Fail closed when there is no UI to confirm. Never silently run
					// repo-controlled agents in an untrusted headless session.
					if (!ctx.hasUI) {
						return {
							content: [
								{
									type: "text",
									text: `Refused: project-local agents (${projectAgents.map((agent) => agent.name).join(", ")}) require an interactive trust confirmation in an untrusted checkout.`,
								},
							],
							details: makeDetails([]),
							isError: true,
						};
					}
					if (params.confirmProjectAgents ?? true) {
						const ok = await ctx.ui.confirm(
							"Run project-local agents?",
							`Agents: ${projectAgents.map((agent) => agent.name).join(", ")}\nSource: ${projectDir ?? "(unknown)"}\n\nProject agents are repo-controlled. Continue only for repositories you trust.`,
						);
						if (!ok) {
							return {
								content: [{ type: "text", text: "Canceled: project-local agents were not approved." }],
								details: makeDetails([]),
								isError: true,
							};
						}
					}
				}
			}

			let approval: ApprovalServer | undefined;
			if (ctx.hasUI) {
				try {
					approval = await createApprovalServer(ctx);
					dispatch.approvalSocketPath = approval.socketPath;
				} catch (error) {
					ctx.ui.notify(
						`subagent: network approval bridge unavailable: ${error instanceof Error ? error.message : String(error)}`,
						"warning",
					);
				}
			}

			try {
			if (params.chain && params.chain.length > 0) {
				const results: AgentRun[] = [];
				let previous = "";
				for (let i = 0; i < params.chain.length; i++) {
					const item = params.chain[i];
					const task = item.task.replace(/\{previous\}/g, previous);
					const result = await runAgent({
						agents,
						defaultCwd: ctx.cwd,
						dispatch,
						agentName: item.agent ?? "worker",
						task,
						cwd: item.cwd,
						step: i + 1,
						signal,
						makeDetails,
						onUpdate: onUpdate
							? (partial) => {
									const current = partial.details?.results[0];
									onUpdate({ content: partial.content, details: makeDetails(current ? [...results, current] : results) });
								}
							: undefined,
					});
					results.push(result);
					if (failed(result)) {
						return {
							content: [
								{
									type: "text",
									text: `Chain stopped at step ${i + 1} (${result.agent}):\n\n${runOutput(result)}`,
								},
							],
							details: makeDetails(results),
							isError: true,
						};
					}
					previous = result.output;
				}
				return {
					content: [{ type: "text", text: results[results.length - 1].output || "(no output)" }],
					details: makeDetails(results),
				};
			}

			if (params.tasks && params.tasks.length > 0) {
				const requestedConcurrency = params.concurrency ?? DEFAULT_CONCURRENCY;
				const concurrency = Math.max(
					1,
					Math.min(MAX_CONCURRENCY, Math.round(Number.isFinite(requestedConcurrency) ? requestedConcurrency : DEFAULT_CONCURRENCY)),
				);
				const results: AgentRun[] = params.tasks.map((item) =>
					emptyRun(item.agent ?? "worker", "builtin", item.task, item.cwd ? path.resolve(ctx.cwd, item.cwd) : ctx.cwd),
				);

				const emit = () => {
					if (!onUpdate) return;
					const done = results.filter((result) => result.status !== "running").length;
					onUpdate({
						content: [{ type: "text", text: `Parallel subagents: ${done}/${results.length} done, ${results.length - done} running...` }],
						details: makeDetails([...results]),
					});
				};
				emit();

				await mapWithConcurrency(params.tasks, concurrency, async (item, index) => {
					const result = await runAgent({
						agents,
						defaultCwd: ctx.cwd,
						dispatch,
						agentName: item.agent ?? "worker",
						task: item.task,
						cwd: item.cwd,
						signal,
						makeDetails,
						onUpdate: (partial) => {
							const current = partial.details?.results[0];
							if (current) results[index] = current;
							emit();
						},
					});
					results[index] = result;
					emit();
				});

				const successCount = results.filter((result) => !failed(result)).length;
				let text = `Parallel subagents: ${successCount}/${results.length} succeeded\n`;
				for (const result of results) {
					const status = failed(result) ? `failed${result.status === "aborted" ? " (aborted)" : ""}` : "completed";
					text += `\n--- ${result.agent} (${status}) ---\n${truncateBytes(runOutput(result), PER_TASK_OUTPUT_CAP)}\n`;
				}
				return {
					content: [{ type: "text", text: truncateBytes(text, TOTAL_OUTPUT_CAP) }],
					details: makeDetails(results),
					isError: successCount === 0,
				};
			}

			const result = await runAgent({
				agents,
				defaultCwd: ctx.cwd,
				dispatch,
				agentName: params.agent ?? "worker",
				task: params.task ?? "",
				cwd: params.cwd,
				signal,
				onUpdate,
				makeDetails,
			});

			if (failed(result)) {
				return {
					content: [{ type: "text", text: `Subagent ${result.agent} ${result.status}: ${runOutput(result)}` }],
					details: makeDetails([result]),
					isError: true,
				};
			}
			return {
				content: [{ type: "text", text: result.output || "(no output)" }],
				details: makeDetails([result]),
			};
			} finally {
				if (approval) await approval.close();
			}
		},

		renderCall(args, theme) {
			const scope = args.agentScope ?? "user";
			let text: string;
			if (args.tasks?.length) {
				text = theme.fg("toolTitle", theme.bold("subagent ")) + theme.fg("accent", `parallel (${args.tasks.length})`);
				text += theme.fg("muted", ` [${scope}]`);
				for (const item of args.tasks.slice(0, 4)) {
					const preview = item.task.length > 50 ? `${item.task.slice(0, 50)}...` : item.task;
					text += `\n  ${theme.fg("accent", item.agent ?? "worker")} ${theme.fg("dim", preview)}`;
				}
				if (args.tasks.length > 4) text += `\n  ${theme.fg("muted", `... +${args.tasks.length - 4} more`)}`;
				return new Text(text, 0, 0);
			}
			if (args.chain?.length) {
				text = theme.fg("toolTitle", theme.bold("subagent ")) + theme.fg("accent", `chain (${args.chain.length})`);
				text += theme.fg("muted", ` [${scope}]`);
				for (let i = 0; i < Math.min(args.chain.length, 4); i++) {
					const item = args.chain[i];
					const preview = item.task.replace(/\{previous\}/g, "").trim();
					text += `\n  ${theme.fg("muted", `${i + 1}.`)} ${theme.fg("accent", item.agent ?? "worker")} ${theme.fg("dim", preview.length > 46 ? `${preview.slice(0, 46)}...` : preview)}`;
				}
				if (args.chain.length > 4) text += `\n  ${theme.fg("muted", `... +${args.chain.length - 4} more`)}`;
				return new Text(text, 0, 0);
			}
			const preview = args.task ? (args.task.length > 70 ? `${args.task.slice(0, 70)}...` : args.task) : "...";
			text = theme.fg("toolTitle", theme.bold("subagent ")) + theme.fg("accent", args.agent ?? "worker");
			text += theme.fg("muted", ` [${scope}]`);
			text += `\n  ${theme.fg("dim", preview)}`;
			return new Text(text, 0, 0);
		},

		renderResult(result, { expanded }, theme) {
			const details = result.details as SubagentDetails | undefined;
			if (!details || details.results.length === 0) {
				const first = result.content[0];
				return new Text(first?.type === "text" ? first.text : "(no output)", 0, 0);
			}

			const renderSteps = (run: AgentRun, limit?: number) => {
				const steps = limit ? run.steps.slice(-limit) : run.steps;
				const skipped = limit && run.steps.length > limit ? run.steps.length - limit : 0;
				let text = skipped > 0 ? `${theme.fg("muted", `... ${skipped} earlier steps`)}\n` : "";
				for (const step of steps) {
					if (step.type === "text") {
						const preview = expanded ? step.text : step.text.split("\n").slice(0, 2).join("\n");
						text += `${theme.fg("toolOutput", preview)}\n`;
					} else {
						text += `${theme.fg("muted", "→ ")}${formatToolCall(step.name, step.args, theme.fg.bind(theme))}\n`;
					}
				}
				return text.trimEnd();
			};

			const aggregate = details.results.reduce(
				(total, run) => {
					total.input += run.usage.input;
					total.output += run.usage.output;
					total.cacheRead += run.usage.cacheRead;
					total.cacheWrite += run.usage.cacheWrite;
					total.cost += run.usage.cost;
					total.contextTokens = Math.max(total.contextTokens, run.usage.contextTokens);
					total.turns += run.usage.turns;
					return total;
				},
				emptyUsage(),
			);

			if (details.mode === "single" && details.results.length === 1) {
				const run = details.results[0];
				const icon = statusIcon(run, theme.fg.bind(theme));
				const header =
					`${icon} ${theme.fg("toolTitle", theme.bold(run.agent))}${theme.fg("muted", ` (${run.agentSource})`)}` +
					(run.error && failed(run) ? ` ${theme.fg("error", run.status)}` : "");

				if (expanded) {
					const container = new Container();
					container.addChild(new Text(header, 0, 0));
					if (run.error && failed(run)) container.addChild(new Text(theme.fg("error", run.error), 0, 0));
					container.addChild(new Spacer(1));
					container.addChild(new Text(theme.fg("muted", "─── Task ───"), 0, 0));
					container.addChild(new Text(theme.fg("dim", run.task), 0, 0));
					container.addChild(new Spacer(1));
					container.addChild(new Text(theme.fg("muted", "─── Activity ───"), 0, 0));
					const steps = renderSteps(run);
					container.addChild(new Text(steps || theme.fg("muted", "(none)"), 0, 0));
					if (run.output) {
						container.addChild(new Spacer(1));
						container.addChild(new Text(theme.fg("muted", "─── Output ───"), 0, 0));
						container.addChild(new Markdown(run.output.trim(), 0, 0, getMarkdownTheme()));
					}
					const usage = formatUsage(run.usage, run.model);
					if (usage) {
						container.addChild(new Spacer(1));
						container.addChild(new Text(theme.fg("dim", usage), 0, 0));
					}
					return container;
				}

				let text = header;
				const steps = renderSteps(run, COLLAPSED_STEPS);
				if (steps) {
					text += `\n${steps}`;
					if (run.steps.length > COLLAPSED_STEPS) text += `\n${theme.fg("muted", "(Ctrl+O to expand)")}`;
				} else if (run.output) {
					text += `\n${theme.fg("toolOutput", run.output.split("\n").slice(0, 4).join("\n"))}`;
				} else {
					text += `\n${theme.fg("muted", run.status === "running" ? "(running...)" : "(no output)")}`;
				}
				const usage = formatUsage(run.usage, run.model);
				if (usage) text += `\n${theme.fg("dim", usage)}`;
				return new Text(text, 0, 0);
			}

			const successCount = details.results.filter((run) => !failed(run)).length;
			const running = details.results.filter((run) => run.status === "running").length;
			const title = details.mode === "parallel" ? "parallel" : "chain";
			const icon = running > 0 ? theme.fg("warning", "⏳") : successCount === details.results.length ? theme.fg("success", "✓") : theme.fg("warning", "◐");
			const status = running > 0 ? `${successCount}/${details.results.length} done, ${running} running` : `${successCount}/${details.results.length} ok`;

			if (expanded) {
				const container = new Container();
				container.addChild(new Text(`${icon} ${theme.fg("toolTitle", theme.bold(`subagent ${title} `))}${theme.fg("accent", status)}`, 0, 0));
				for (const run of details.results) {
					const runIcon = statusIcon(run, theme.fg.bind(theme));
					const label = run.step ? `Step ${run.step}: ${run.agent}` : run.agent;
					container.addChild(new Spacer(1));
					container.addChild(new Text(`${theme.fg("muted", "─── ")}${theme.fg("accent", label)} ${runIcon}`, 0, 0));
					container.addChild(new Text(theme.fg("muted", "Task: ") + theme.fg("dim", run.task), 0, 0));
					const steps = renderSteps(run);
					if (steps) container.addChild(new Text(steps, 0, 0));
					if (run.error && failed(run)) container.addChild(new Text(theme.fg("error", `Error: ${run.error}`), 0, 0));
					if (run.output) {
						container.addChild(new Spacer(1));
						container.addChild(new Markdown(run.output.trim(), 0, 0, getMarkdownTheme()));
					}
					const usage = formatUsage(run.usage, run.model);
					if (usage) container.addChild(new Text(theme.fg("dim", usage), 0, 0));
				}
				const total = formatUsage(aggregate);
				if (total) {
					container.addChild(new Spacer(1));
					container.addChild(new Text(theme.fg("dim", `Total: ${total}`), 0, 0));
				}
				return container;
			}

			let text = `${icon} ${theme.fg("toolTitle", theme.bold(`subagent ${title} `))}${theme.fg("accent", status)}`;
			for (const run of details.results) {
				const runIcon = statusIcon(run, theme.fg.bind(theme));
				const label = run.step ? `Step ${run.step}: ${run.agent}` : run.agent;
				text += `\n\n${theme.fg("muted", "─── ")}${theme.fg("accent", label)} ${runIcon}`;
				const steps = renderSteps(run, 5);
				if (steps) text += `\n${steps}`;
				else if (run.output) text += `\n${theme.fg("toolOutput", run.output.split("\n").slice(0, 3).join("\n"))}`;
				else text += `\n${theme.fg("muted", run.status === "running" ? "(running...)" : "(no output)")}`;
			}
			if (running === 0) {
				const total = formatUsage(aggregate);
				if (total) text += `\n\n${theme.fg("dim", `Total: ${total}`)}`;
			}
			if (!expanded) text += `\n${theme.fg("muted", "(Ctrl+O to expand)")}`;
			return new Text(text, 0, 0);
		},
	});
}
