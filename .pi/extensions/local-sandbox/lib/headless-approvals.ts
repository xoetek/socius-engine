/**
 * Headless network-approval record keeping for local-sandbox.
 *
 * There is no UI or approval socket in an unattended role/subagent process, so
 * the request is denied immediately (fail-closed) but recorded in two places:
 *   - .runtime/sandbox-denials.jsonl — audit trail of every denial;
 *   - .runtime/approvals/<gate>.jsonl — a pending architect request (same schema
 *     as automation/workflow/approvals.mjs) so the conductor pauses and the
 *     architect can inspect/answer it.
 *
 * The queue answer does not silently grant network access: the queued options are
 * `acknowledge` (the architect saw the denial; a no-op for access) and `deny`, with
 * `deny` as the fail-closed default. To actually grant access the architect must
 * update policy (e.g. allowDomains/allowLoopbackPorts) or rerun with approval.
 */
import { randomBytes } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

export interface HeadlessDenialRequest {
	command: string;
	cwd: string;
	agent: string;
	key?: string;
}

function sanitizeGate(gate: string): string {
	return String(gate || "no-gate").replace(/[^\w.-]+/g, "_");
}

function activeGate(root: string): string {
	const tasks = join(root, "docs", "engineering", "TASKS.md");
	if (!existsSync(tasks)) return "";
	const line = readFileSync(tasks, "utf8")
		.split(/\r?\n/)
		.find((entry) => entry.startsWith("Gate:"));
	if (!line) return "";
	return line.replace(/^Gate:\s*/, "").replace(/\s*\(merged\).*$/, "").trim();
}

export function recordHeadlessDenial(
	root: string,
	request: HeadlessDenialRequest,
): { denialFile: string; approvalFile: string; approvalId: string } {
	const runtimeDir = join(root, ".runtime");
	mkdirSync(runtimeDir, { recursive: true });
	const ts = new Date().toISOString();
	const denialFile = join(runtimeDir, "sandbox-denials.jsonl");
	appendFileSync(
		denialFile,
		`${JSON.stringify({
			ts,
			reason: "headless: no UI and no approval socket",
			...request,
		})}\n`,
		"utf8",
	);

	const gate = activeGate(root) || "no-gate";
	const approvalsDir = join(runtimeDir, "approvals");
	mkdirSync(approvalsDir, { recursive: true });
	const approvalFile = join(approvalsDir, `${sanitizeGate(gate)}.jsonl`);
	const approvalId = `A-sbx-${Date.now().toString(36)}-${randomBytes(2).toString("hex")}`;
	const what = request.key ?? request.command;
	appendFileSync(
		approvalFile,
		`${JSON.stringify({
			type: "request",
			id: approvalId,
			gate,
			role: "sandbox",
			question: `Headless ${request.agent} network request denied: ${String(what).slice(0, 240)}`,
			options: ["acknowledge", "deny"],
			default: "deny",
			blocking: false,
			context: JSON.stringify({
				agent: request.agent,
				cwd: request.cwd,
				command: request.command,
				key: request.key ?? null,
				note: "fail-closed denial recorded; update allowDomains/allowLoopbackPorts or rerun explicitly",
			}),
			createdAt: ts,
		})}\n`,
		"utf8",
	);
	return { denialFile, approvalFile, approvalId };
}
