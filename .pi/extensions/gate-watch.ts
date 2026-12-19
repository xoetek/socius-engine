/**
 * Gate watcher — keeps the architect session aware of a detached gate loop.
 *
 * Only active in the architect role (PI_ROLE=architect) or with PI_GATE_WATCH=1.
 * Polls .runtime/gate-loop/<gate>/status.json and events.jsonl:
 *   - shows live progress in the status bar (ctx.ui.setStatus);
 *   - injects a custom message / wakes the architect only on actionable events
 *     (approval needed, blocked, audit verdict, merge-ready, failure, limits,
 *     scope violation, cleanup ready);
 *   - ignores ordinary progress so the architect can keep talking to the user.
 */

import { spawnSync } from "node:child_process";
import * as fs from "node:fs";
import * as path from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

const ATTENTION_EVENTS = new Set([
	"approval_needed",
	"audit_verdict",
	"blocked",
	"cleanup_result",
	"failed",
	"max_rounds",
	"max_steps",
	"merge_ready",
	"scope_violation",
]);

function sanitizeGate(gate: string): string {
	return String(gate || "no-gate").replace(/[^\w.-]+/g, "_");
}

function findRoot(): string | null {
	const starts = [process.env.PI_CONTRACT_ROOT, process.cwd()].filter(Boolean) as string[];
	for (const start of starts) {
		let current = path.resolve(start);
		for (let depth = 0; depth < 12; depth++) {
			if (fs.existsSync(path.join(current, "docs", "engineering", "TASKS.md"))) return current;
			const parent = path.dirname(current);
			if (parent === current) break;
			current = parent;
		}
	}
	return null;
}

function activeGate(root: string): string {
	const file = path.join(root, "docs", "engineering", "TASKS.md");
	try {
		const line = fs
			.readFileSync(file, "utf8")
			.split(/\r?\n/)
			.find((entry) => entry.startsWith("Gate:"));
		if (!line) return "";
		return line.replace(/^Gate:\s*/, "").replace(/\s*\(merged\).*$/, "").trim();
	} catch {
		return "";
	}
}

interface GateEvent {
	ts?: string;
	type?: string;
	role?: string;
	command?: string;
	status?: string;
	message?: string;
}

function readJson(file: string): Record<string, any> | null {
	try {
		return JSON.parse(fs.readFileSync(file, "utf8"));
	} catch {
		return null;
	}
}

function readEventLines(file: string): GateEvent[] {
	try {
		return fs
			.readFileSync(file, "utf8")
			.split(/\r?\n/)
			.filter((line) => line.trim().length > 0)
			.flatMap((line) => {
				try {
					return [JSON.parse(line) as GateEvent];
				} catch {
					return [];
				}
			});
	} catch {
		return [];
	}
}

function formatStatusBar(gate: string, status: Record<string, any>): string {
	const state = status.status || "unknown";
	const role = status.role ? ` ${status.role}${status.command ? `/${status.command}` : ""}` : "";
	const message = status.message ? ` — ${String(status.message).slice(0, 80)}` : "";
	return `gate ${status.gate || gate}: ${state}${role}${message}`;
}

function formatEvent(event: GateEvent): string {
	const who = event.role ? `${event.role}${event.command ? `/${event.command}` : ""}` : "";
	const detail = [event.status, event.message].filter(Boolean).join(" — ");
	return `- ${event.type || "event"} ${who ? `(${who})` : ""}${detail ? `: ${detail}` : ""}`.replace(/\s+/g, " ").trim();
}

function isEnabled(): boolean {
	if (process.env.PI_GATE_WATCH === "0") return false;
	if (process.env.PI_GATE_WATCH === "1") return true;
	return process.env.PI_ROLE === "architect";
}

interface GateControlParams {
	action?: string;
	gate?: string;
	worktree?: string;
	maxRounds?: number;
	maxSteps?: number;
	timeout?: number;
	limit?: number;
	noNotify?: boolean;
}

const GATE_ACTIONS = ["start", "resume", "status", "events", "pause", "stop"];

/**
 * Run gate-supervisor.mjs from the pi process (outside the local-sandbox bwrap used for
 * bash tool calls). A detached conductor started inside a sandboxed bash call dies with
 * that call's PID namespace and its child roles inherit the bash sandbox's masked
 * auth.json/env, so background control must not go through the bash tool.
 */
function runGateSupervisor(params: GateControlParams): { text: string; isError: boolean; action: string; gate: string } {
	const root = findRoot();
	const action = String(params.action ?? "status").trim();
	const gate = String(params.gate ?? (root ? activeGate(root) : "")).trim();
	if (!root) return { text: "gate_control: cannot locate repo root (PI_CONTRACT_ROOT/cwd)", isError: true, action, gate };
	if (!GATE_ACTIONS.includes(action)) {
		return {
			text: `gate_control: unknown action '${action}' (expected ${GATE_ACTIONS.join("|")})`,
			isError: true,
			action,
			gate,
		};
	}
	const script = path.join(root, "automation", "workflow", "gate-supervisor.mjs");
	if (!fs.existsSync(script)) {
		return { text: `gate_control: missing ${script}`, isError: true, action, gate };
	}
	const args = [script, action];
	if (gate) args.push("--gate", gate);
	if (params.worktree) args.push("--worktree", String(params.worktree));
	if ((action === "start" || action === "resume") && params.maxRounds !== undefined) {
		args.push("--max-rounds", String(params.maxRounds));
	}
	if ((action === "start" || action === "resume") && params.maxSteps !== undefined) {
		args.push("--max-steps", String(params.maxSteps));
	}
	if ((action === "start" || action === "resume") && params.timeout !== undefined) {
		args.push("--timeout", String(params.timeout));
	}
	if (action === "events" && params.limit !== undefined) args.push("--limit", String(params.limit));
	if (params.noNotify) args.push("--no-notify");
	const result = spawnSync(process.execPath, args, {
		cwd: root,
		encoding: "utf8",
		timeout: action === "stop" ? 15000 : 30000,
		env: process.env,
	});
	const output = [result.stdout?.trim(), result.stderr?.trim()].filter(Boolean).join("\n");
	const error = result.error ? `spawn error: ${result.error.message}` : "";
	const text =
		[output, error].filter(Boolean).join("\n") ||
		`gate_control ${action}: exit ${result.status ?? 1}${action === "start" || action === "resume" ? " (conductor started outside the bash sandbox)" : ""}`;
	const failed = Boolean(result.error) || (result.status !== null && result.status !== 0 && action !== "wait");
	return { text, isError: failed, action, gate };
}

export default function (pi: ExtensionAPI) {
	if (!isEnabled()) return;

	let timer: NodeJS.Timeout | undefined;
	let ctxRef: ExtensionContext | undefined;
	let root: string | null = null;
	let gate = "";
	let lastTargetFile: string | null = null;
	let lastEventCount = 0;
	// Attention events that arrived while the session was busy; flushed as one message when idle.
	let pendingAttention: GateEvent[] = [];

	pi.registerTool({
		name: "gate_control",
		label: "Gate conductor",
		description: [
			"Start or control the detached autonomous gate conductor (gate-supervisor.mjs).",
			"Actions: start, resume, status, events, pause, stop.",
			"Use this tool instead of running gate-supervisor.mjs through bash: the architect bash tool runs",
			"inside local-sandbox, where a detached background conductor dies with the bash PID namespace and",
			"its child roles inherit the masked auth.json/network namespace.",
		].join(" "),
		promptSnippet: "gate_control: start/resume/status/events/pause/stop the detached gate conductor outside the bash sandbox",
		promptGuidelines: [
			"Use gate_control to start/resume the autonomous gauntlet; never start gate-supervisor.mjs via the bash tool.",
			"After start/resume, keep talking to the user; gate-watch injects a message when actionable events arrive.",
			"Use gate_control status/events for progress checks and pause/stop when the user asks.",
		],
		parameters: Type.Object({
			action: Type.String({ description: "start | resume | status | events | pause | stop" }),
			gate: Type.Optional(Type.String({ description: "Gate id (default: active gate in docs/engineering/TASKS.md)" })),
			worktree: Type.Optional(Type.String({ description: "Override worktree path (default: from TASKS.md/gate-root)" })),
			maxRounds: Type.Optional(Type.Number({ description: "start/resume: max remediation rounds (default 3)" })),
			maxSteps: Type.Optional(Type.Number({ description: "start/resume: max role runs per invocation (default 12)" })),
			timeout: Type.Optional(Type.Number({ description: "start/resume: per-role timeout in seconds (default 1800)" })),
			limit: Type.Optional(Type.Number({ description: "events: max recent events" })),
			noNotify: Type.Optional(Type.Boolean({ description: "start/resume: suppress desktop notifications" })),
		}),
		async execute(_toolCallId, params: GateControlParams) {
			const result = runGateSupervisor(params ?? {});
			// Seen-marking: after any action (including an error result), everything currently in the
			// watched events file counts as observed, and buffered attention events are dropped, so an
			// event the architect acted on through the tool is never injected later as a follow-up.
			try {
				markCurrentEventsSeen();
			} catch {
				// seen-marking is best-effort and must not break the tool result
			}
			return {
				content: [{ type: "text", text: result.text }],
				details: { action: result.action, gate: result.gate },
				isError: result.isError,
			};
		},
	});

	function eventFileFor(targetRoot: string | null, targetGate: string): string | null {
		if (!targetRoot || !targetGate) return null;
		return path.join(targetRoot, ".runtime", "gate-loop", sanitizeGate(targetGate), "events.jsonl");
	}

	function eventFile(): string | null {
		return eventFileFor(root, gate);
	}

	function refreshTarget(): void {
		const nextRoot = findRoot();
		const nextGate = nextRoot ? activeGate(nextRoot) : "";
		const nextFile = eventFileFor(nextRoot, nextGate);
		const targetChanged = nextRoot !== root || nextGate !== gate || nextFile !== lastTargetFile;
		root = nextRoot;
		gate = nextGate;
		if (targetChanged) {
			// Baseline to the new target's current length so a gate rename or event-file
			// switch never replays historical attention events.
			lastTargetFile = nextFile;
			lastEventCount = nextFile ? readEventLines(nextFile).length : 0;
			pendingAttention = [];
		}
	}

	function markCurrentEventsSeen(): void {
		refreshTarget();
		const file = eventFile();
		lastEventCount = file ? readEventLines(file).length : 0;
		pendingAttention = [];
	}

	function statusFile(): string | null {
		if (!root || !gate) return null;
		return path.join(root, ".runtime", "gate-loop", sanitizeGate(gate), "status.json");
	}

	function poll(): void {
		refreshTarget();
		if (!root || !gate) return;
		const sFile = statusFile();
		const eFile = eventFile();
		if (!sFile || !eFile) return;
		const status = readJson(sFile);
		if (ctxRef?.hasUI) {
			try {
				ctxRef.ui.setStatus("gate-loop", status ? formatStatusBar(gate, status) : undefined);
			} catch {
				// status bar is best-effort
			}
		}

		const events = readEventLines(eFile);
		if (events.length < lastEventCount) {
			lastEventCount = 0;
			pendingAttention = [];
		}
		const fresh = events.slice(lastEventCount);
		lastEventCount = events.length;
		const attention = fresh.filter((event) => event.type && ATTENTION_EVENTS.has(event.type));
		if (attention.length > 0) pendingAttention.push(...attention);

		// While the session is busy, keep buffering instead of queueing one follow-up per poll.
		const busy = Boolean(ctxRef && typeof ctxRef.isIdle === "function" && !ctxRef.isIdle());
		if (busy || pendingAttention.length === 0) return;
		const combined = pendingAttention;
		pendingAttention = [];
		const body = [
			`Gate loop update for ${gate}:`,
			...combined.map(formatEvent),
			"",
			"Check `node automation/workflow/gate-supervisor.mjs status`, handle any pending approval with `automation/workflow/approvals.mjs`, or report to the user.",
		].join("\n");
		if (ctxRef?.hasUI) {
			try {
				ctxRef.ui.notify(`gate-loop: ${combined[combined.length - 1].type}`, "info");
			} catch {
				// best effort
			}
		}
		pi.sendMessage({ customType: "gate-loop", content: body, display: true }, { triggerTurn: true });
	}

	pi.on("session_start", async (_event, ctx) => {
		ctxRef = ctx;
		refreshTarget();
		poll();
		const interval = Number(process.env.PI_GATE_WATCH_INTERVAL_MS ?? 1000);
		timer = setInterval(() => {
			poll();
		}, Number.isFinite(interval) && interval >= 250 ? interval : 1000);
	});

	pi.on("session_shutdown", async () => {
		if (timer) clearInterval(timer);
		timer = undefined;
		if (ctxRef?.hasUI) {
			try {
				ctxRef.ui.setStatus("gate-loop", undefined);
			} catch {
				// best effort
			}
		}
		ctxRef = undefined;
	});
}
