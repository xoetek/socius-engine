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

import * as fs from "node:fs";
import * as path from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";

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

export default function (pi: ExtensionAPI) {
	if (!isEnabled()) return;

	let timer: NodeJS.Timeout | undefined;
	let ctxRef: ExtensionContext | undefined;
	let root: string | null = null;
	let gate = "";
	let lastEventCount = 0;

	function refreshTarget(): void {
		root = findRoot();
		gate = root ? activeGate(root) : "";
	}

	function eventFile(): string | null {
		if (!root || !gate) return null;
		return path.join(root, ".runtime", "gate-loop", sanitizeGate(gate), "events.jsonl");
	}

	function statusFile(): string | null {
		if (!root || !gate) return null;
		return path.join(root, ".runtime", "gate-loop", sanitizeGate(gate), "status.json");
	}

	function poll(): void {
		const previousGate = gate;
		refreshTarget();
		if (gate !== previousGate) lastEventCount = 0;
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
		if (events.length < lastEventCount) lastEventCount = 0;
		const fresh = events.slice(lastEventCount);
		lastEventCount = events.length;
		const attention = fresh.filter((event) => event.type && ATTENTION_EVENTS.has(event.type));
		if (attention.length === 0) return;

		const body = [
			`Gate loop update for ${gate}:`,
			...attention.map(formatEvent),
			"",
			"Check `node automation/workflow/gate-supervisor.mjs status`, handle any pending approval with `automation/workflow/approvals.mjs`, or report to the user.",
		].join("\n");
		if (ctxRef?.hasUI) {
			try {
				ctxRef.ui.notify(`gate-loop: ${attention[attention.length - 1].type}`, "info");
			} catch {
				// best effort
			}
		}
		const busy = ctxRef && typeof ctxRef.isIdle === "function" && !ctxRef.isIdle();
		pi.sendMessage(
			{ customType: "gate-loop", content: body, display: true },
			busy ? { triggerTurn: true, deliverAs: "followUp" } : { triggerTurn: true },
		);
	}

	pi.on("session_start", async (_event, ctx) => {
		ctxRef = ctx;
		refreshTarget();
		const eFile = eventFile();
		lastEventCount = eFile ? readEventLines(eFile).length : 0;
		poll();
		const interval = Number(process.env.PI_GATE_WATCH_INTERVAL_MS ?? 1000);
		timer = setInterval(() => {
			if (!root || !gate) refreshTarget();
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
