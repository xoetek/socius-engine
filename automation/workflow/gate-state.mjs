#!/usr/bin/env node
/**
 * Atomic state/event writer for the background gate loop.
 *
 * Used by automation/workflow/gate-loop.sh and gate-supervisor.mjs.
 * Files live under .runtime/gate-loop/<gate>-<feature|cleanup>/:
 *   status.json   — current loop state (atomic replace)
 *   events.jsonl  — append-only event stream for gate-watch / status
 *
 * Usage:
 *   gate-state.mjs set --state-dir DIR [--reset] [--gate G] [--status S]
 *       [--phase P] [--action A] [--role R] [--command C] [--message M]
 *       [--pid N] [--exit-code N] [--exitCode N] [--remediation-rounds N]
 *       [--remediation_rounds N] [--steps N] [--worktree W] [--branch B] [--log L]
 *   gate-state.mjs event --state-dir DIR --type TYPE [--gate G] [--role R]
 *       [--command C] [--message M] [--status S]
 */
import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";

function fail(message, code = 2) {
	process.stderr.write(`gate-state: ${message}\n`);
	process.exit(code);
}

function parseArgs(argv) {
	const command = argv[0];
	const opts = {};
	for (let i = 1; i < argv.length; i++) {
		const arg = argv[i];
		if (!arg.startsWith("--")) continue;
		const key = arg.slice(2);
		const eq = key.indexOf("=");
		if (eq !== -1) {
			opts[key.slice(0, eq)] = key.slice(eq + 1);
		} else if (key === "reset") {
			opts.reset = true;
		} else {
			opts[key] = argv[++i] ?? "";
		}
	}
	return { command, opts };
}

function stateDir(opts) {
	const dir = opts["state-dir"];
	if (!dir) fail("--state-dir is required");
	mkdirSync(dir, { recursive: true });
	return dir;
}

function numeric(value) {
	if (value === undefined || value === "") return undefined;
	const n = Number(value);
	return Number.isFinite(n) ? n : undefined;
}

// Phase state dirs are <gate>-feature / <gate>-cleanup. Mirror writes to the legacy
// <gate> path best-effort so gate-watch keeps observing whichever phase is active,
// while the canonical feature/cleanup files stay separate.
function legacyStateDir(dir) {
	const trimmed = String(dir).replace(/[\\/]+$/, "");
	const match = trimmed.match(/^(.*)-(feature|cleanup)$/);
	return match ? match[1] : null;
}

function setStatus(opts) {
	const dir = stateDir(opts);
	const file = join(dir, "status.json");
	const now = new Date().toISOString();
	let current = {};
	if (!opts.reset && existsSync(file)) {
		try {
			current = JSON.parse(readFileSync(file, "utf8"));
		} catch {
			current = {};
		}
	}
	if (opts.reset) current = {};
	const next = { ...current };
	const fields = ["gate", "status", "phase", "action", "role", "command", "message", "worktree", "branch", "log"];
	for (const field of fields) {
		if (opts[field] !== undefined) next[field] = opts[field];
	}
	const numericFields = [
		["pid", ["pid"]],
		["exitCode", ["exitCode", "exit-code"]],
		["remediation_rounds", ["remediation_rounds", "remediation-rounds"]],
		["steps", ["steps"]],
	];
	for (const [field, keys] of numericFields) {
		let raw;
		for (const key of keys) {
			if (opts[key] !== undefined) {
				raw = opts[key];
				break;
			}
		}
		const n = numeric(raw);
		if (n !== undefined) next[field] = n;
	}
	if (!next.startedAt) next.startedAt = opts["started-at"] || now;
	if (opts["started-at"]) next.startedAt = opts["started-at"];
	next.updatedAt = now;
	const text = `${JSON.stringify(next, null, 2)}\n`;
	const tmp = `${file}.${process.pid}.tmp`;
	writeFileSync(tmp, text, "utf8");
	renameSync(tmp, file);
	const legacy = legacyStateDir(dir);
	if (legacy) {
		try {
			mkdirSync(legacy, { recursive: true });
			const compat = join(legacy, "status.json");
			const compatTmp = `${compat}.${process.pid}.tmp`;
			writeFileSync(compatTmp, text, "utf8");
			renameSync(compatTmp, compat);
		} catch {
			// compatibility mirror is best-effort
		}
	}
}

function addEvent(opts) {
	const dir = stateDir(opts);
	const type = opts.type;
	if (!type) fail("event needs --type");
	const event = {
		ts: new Date().toISOString(),
		type,
	};
	for (const field of ["gate", "role", "command", "message", "status", "action"]) {
		if (opts[field]) event[field] = opts[field];
	}
	const line = `${JSON.stringify(event)}\n`;
	appendFileSync(join(dir, "events.jsonl"), line, "utf8");
	const legacy = legacyStateDir(dir);
	if (legacy) {
		try {
			mkdirSync(legacy, { recursive: true });
			appendFileSync(join(legacy, "events.jsonl"), line, "utf8");
		} catch {
			// compatibility mirror is best-effort
		}
	}
}

const { command, opts } = parseArgs(process.argv.slice(2));
if (command === "set") setStatus(opts);
else if (command === "event") addEvent(opts);
else {
	process.stderr.write("usage: gate-state.mjs <set|event> --state-dir DIR ...\n");
	process.exit(2);
}
