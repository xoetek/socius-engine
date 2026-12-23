#!/usr/bin/env node
/**
 * Background supervisor for the gate loop.
 *
 * The architect starts a detached loop, then returns to conversation. State lives
 * under .runtime/gate-loop/<gate>-<feature|cleanup>/:
 *   status.json   — current phase/status/role/pid (written by gate-loop.sh)
 *   events.jsonl  — append-only events (role_start, approval_needed, merge_ready, ...)
 *   loop.log      — stdout/stderr of the detached loop
 *   pause/stop    — control markers consumed by gate-loop.sh
 *
 * Usage:
 *   gate-supervisor.mjs start  [--gate G] [--worktree W] [--max-rounds N]
 *                              [--max-steps N] [--timeout SEC] [--no-notify] [--json]
 *   gate-supervisor.mjs resume [same options as start]
 *   gate-supervisor.mjs status [--gate G] [--json] [--tail N]
 *   gate-supervisor.mjs events [--gate G] [--limit N] [--json]
 *   gate-supervisor.mjs wait   [--gate G] [--timeout SEC] [--json]
 *   gate-supervisor.mjs pause  [--gate G]
 *   gate-supervisor.mjs stop   [--gate G]
 */
import { execFileSync, spawn, spawnSync } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, isAbsolute, join, resolve } from "node:path";
import { sanitizeGate } from "./gate-key.mjs";

const TERMINAL = new Set([
	"merge-ready",
	"awaiting-approval",
	"blocked",
	"failed",
	"max-rounds",
	"max-steps",
	"paused",
	"stopped",
	"done",
]);

function fail(message, code = 2) {
	process.stderr.write(`gate-supervisor: ${message}\n`);
	process.exit(code);
}

function repoRoot() {
	try {
		const top = execFileSync("git", ["rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
		const common = execFileSync("git", ["rev-parse", "--git-common-dir"], { encoding: "utf8" }).trim();
		const commonAbs = isAbsolute(common) ? common : resolve(top, common);
		return dirname(commonAbs);
	} catch {
		return process.cwd();
	}
}

function readTasksGate(root) {
	const tasks = join(root, "docs", "engineering", "TASKS.md");
	if (!existsSync(tasks)) return "";
	const line = readFileSync(tasks, "utf8")
		.split(/\r?\n/)
		.find((entry) => entry.startsWith("Gate:"));
	if (!line) return "";
	return line.replace(/^Gate:\s*/, "").replace(/\s*\(merged\).*$/, "").trim();
}

function readTasksBranch(root) {
	const tasks = join(root, "docs", "engineering", "TASKS.md");
	if (!existsSync(tasks)) return "";
	const line = readFileSync(tasks, "utf8")
		.split(/\r?\n/)
		.find((entry) => entry.startsWith("Branch:"));
	if (!line) return "";
	return line.replace(/^Branch:\s*/, "").trim();
}

function readTasksWorktree(root) {
	const tasks = join(root, "docs", "engineering", "TASKS.md");
	if (!existsSync(tasks)) return "";
	const line = readFileSync(tasks, "utf8")
		.split(/\r?\n/)
		.find((entry) => entry.startsWith("Worktree:"));
	if (!line) return "";
	const raw = line.replace(/^Worktree:\s*/, "").trim();
	if (!raw || /^(none|—|-)$/i.test(raw)) return "";
	return isAbsolute(raw) ? raw : resolve(root, raw);
}

function gateFromOpts(root, opts) {
	const gate = opts.gate || process.env.PI_GATE || readTasksGate(root);
	if (!gate) fail("no active gate: pass --gate or set Gate: in docs/engineering/TASKS.md");
	return gate;
}

function phaseForBranch(branch) {
	return /^chore[\/-]/.test(String(branch || "").trim()) ? "cleanup" : "feature";
}

function worktreeBranch(worktree) {
	if (!worktree) return "";
	try {
		return execFileSync("git", ["-C", String(worktree), "symbolic-ref", "--short", "HEAD"], {
			encoding: "utf8",
			stdio: ["ignore", "pipe", "ignore"],
		}).trim();
	} catch {
		return "";
	}
}

function phaseFromOpts(root, opts) {
	if (opts && (opts.phase === "feature" || opts.phase === "cleanup")) return opts.phase;
	const worktree = (opts && opts.worktree) || readTasksWorktree(root);
	const actualBranch = worktree ? worktreeBranch(worktree) : "";
	if (actualBranch) return phaseForBranch(actualBranch);
	return phaseForBranch(readTasksBranch(root));
}

function stateDir(root, gate, phase, fallback = false) {
	const key = sanitizeGate(gate);
	const preferred = join(root, ".runtime", "gate-loop", `${key}-${phase}`);
	if (!fallback) return preferred;
	if (existsSync(preferred)) return preferred;
	const other = join(root, ".runtime", "gate-loop", `${key}-${phase === "feature" ? "cleanup" : "feature"}`);
	if (existsSync(other)) return other;
	const legacy = join(root, ".runtime", "gate-loop", key);
	if (existsSync(legacy)) return legacy;
	return preferred;
}

// Mirror writes to the legacy <gate> path best-effort so gate-watch keeps observing the active
// phase while the canonical <gate>-feature / <gate>-cleanup files stay separate.
function legacyStateDir(dir) {
	const trimmed = String(dir).replace(/[\\/]+$/, "");
	const match = trimmed.match(/^(.*)-(feature|cleanup)$/);
	return match ? match[1] : null;
}

function readStatusDir(dir) {
	const file = join(dir, "status.json");
	if (!existsSync(file)) return null;
	try {
		return JSON.parse(readFileSync(file, "utf8"));
	} catch {
		return null;
	}
}

function writeStatusDir(dir, partial) {
	mkdirSync(dir, { recursive: true });
	const file = join(dir, "status.json");
	let current = {};
	if (existsSync(file)) {
		try {
			current = JSON.parse(readFileSync(file, "utf8"));
		} catch {
			current = {};
		}
	}
	const next = { ...current, ...partial, updatedAt: new Date().toISOString() };
	if (!next.startedAt) next.startedAt = next.updatedAt;
	const text = `${JSON.stringify(next, null, 2)}\n`;
	writeFileSync(file, text, "utf8");
	const legacy = legacyStateDir(dir);
	if (legacy) {
		try {
			mkdirSync(legacy, { recursive: true });
			writeFileSync(join(legacy, "status.json"), text, "utf8");
		} catch {
			// compatibility mirror is best-effort
		}
	}
}

function appendEventDir(dir, event) {
	mkdirSync(dir, { recursive: true });
	const line = `${JSON.stringify({ ts: new Date().toISOString(), ...event })}\n`;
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

function readEventsDir(dir) {
	const file = join(dir, "events.jsonl");
	if (!existsSync(file)) return [];
	const events = [];
	for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
		if (!line.trim()) continue;
		try {
			events.push(JSON.parse(line));
		} catch {
			// ignore malformed line
		}
	}
	return events;
}

function pendingApprovals(root, gate) {
	const file = join(root, ".runtime", "approvals", `${sanitizeGate(gate)}.jsonl`);
	if (!existsSync(file)) return [];
	const records = new Map();
	for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
		if (!line.trim()) continue;
		let event;
		try {
			event = JSON.parse(line);
		} catch {
			continue;
		}
		if (event.type === "request" && event.id) records.set(event.id, { ...event, status: "pending" });
		else if (event.type === "answer" && event.id && records.has(event.id)) records.get(event.id).status = "answered";
	}
	return [...records.values()].filter((record) => record.status === "pending");
}

function isAlive(pid) {
	if (!pid || !Number.isFinite(Number(pid))) return false;
	try {
		process.kill(Number(pid), 0);
		return true;
	} catch (error) {
		return error && error.code === "EPERM";
	}
}

function parseArgs(argv) {
	const command = argv[0] && !argv[0].startsWith("-") ? argv[0] : "status";
	const start = argv[0] && !argv[0].startsWith("-") ? 1 : 0;
	const opts = {};
	for (let i = start; i < argv.length; i++) {
		const arg = argv[i];
		if (!arg.startsWith("--")) continue;
		const key = arg.slice(2);
		const eq = key.indexOf("=");
		if (eq !== -1) {
			opts[key.slice(0, eq)] = key.slice(eq + 1);
		} else if (["json", "no-notify", "help"].includes(key)) {
			opts[key] = true;
		} else {
			opts[key] = argv[++i] ?? "";
		}
	}
	return { command, opts };
}

function usage() {
	process.stdout.write(
		readFileSync(new URL(import.meta.url), "utf8").split("*/")[0].replace(/^\/\*\*\n?/, ""),
	);
}

function formatStatus(root, gate, status, pending, dir) {
	if (!status) return `gate-supervisor: no status for ${gate} (state ${dir})`;
	const alive = status.pid ? isAlive(status.pid) : false;
	const dirName = String(dir || "").split(/[\\/]/).filter(Boolean).pop() || sanitizeGate(gate);
	const lines = [
		`Gate:      ${status.gate || gate}`,
		`Status:    ${status.status || "unknown"}${status.status === "running" && !alive ? " (stale pid)" : ""}`,
		`Phase:     ${status.phase || "-"}`,
		`Action:    ${status.action || "-"}`,
		`Role:      ${status.role ? `${status.role}/${status.command || ""}` : "-"}`,
		`Message:   ${status.message || "-"}`,
		`PID:       ${status.pid ?? "-"} (${alive ? "alive" : "dead"})`,
		`Started:   ${status.startedAt || "-"}`,
		`Updated:   ${status.updatedAt || "-"}`,
		`Log:       ${status.log || join(".runtime", "gate-loop", dirName, "loop.log")}`,
		`Approvals: ${pending.length} pending`,
	];
	if (status.worktree) lines.push(`Worktree:  ${status.worktree}`);
	if (status.branch) lines.push(`Branch:    ${status.branch}`);
	if (pending.length) {
		lines.push("Pending approval(s):");
		for (const record of pending) lines.push(`  ${record.id}  ${record.role}: ${record.question}`);
	}
	return lines.join("\n");
}

function sleep(ms) {
	return new Promise((resolveSleep) => setTimeout(resolveSleep, ms));
}

function startLoop(root, gate, opts, isResume, phase) {
	const dir = stateDir(root, gate, phase);
	mkdirSync(dir, { recursive: true });
	const current = readStatusDir(dir);
	if (current && (current.status === "running" || current.status === "starting") && isAlive(current.pid)) {
		fail(`gate loop already running for ${gate} (pid ${current.pid})`, 1);
	}
	rmSync(join(dir, "stop"), { force: true });
	rmSync(join(dir, "pause"), { force: true });

	const loopPath = join(root, "automation", "workflow", "gate-loop.sh");
	if (!existsSync(loopPath)) fail(`missing loop script: ${loopPath}`);
	// Node on Windows builds backslash paths; Git Bash / WSL bash expects forward slashes.
	const loop = loopPath.replace(/\\/g, "/");
	const log = join(dir, "loop.log");
	const logPosix = log.replace(/\\/g, "/");
	const args = [loop, "--gate", gate];
	if (opts.worktree) args.push("--worktree", String(opts.worktree).replace(/\\/g, "/"));
	if (opts["max-rounds"]) args.push("--max-rounds", opts["max-rounds"]);
	if (opts["max-steps"]) args.push("--max-steps", opts["max-steps"]);
	if (opts.timeout) args.push("--timeout", opts.timeout);
	if (opts["no-notify"]) args.push("--no-notify");
	const bashBin = process.env.PI_BASH || "bash";

	const startedAt = new Date().toISOString();
	// Write the initial state before spawning: the child overwrites it immediately with
	// its own PID/phase, and a post-spawn write here would race with that update.
	writeStatusDir(dir, {
		gate,
		status: "starting",
		phase: "spawn",
		action: isResume ? "resume" : "start",
		message: isResume ? "resuming gate loop" : "starting gate loop",
		startedAt,
		log: join(".runtime", "gate-loop", `${sanitizeGate(gate)}-${phase}`, "loop.log"),
		worktree: opts.worktree || undefined,
		exitCode: undefined,
	});
	// Redirect inside bash rather than passing a Node file descriptor as stdio:
	// Git Bash on Windows exits 1 when a raw inherited fd is used as stdout.
	const shell = 'log="$1"; shift; exec "$@" >>"$log" 2>&1';
	const child = spawn(bashBin, ["-c", shell, "gate-supervisor", logPosix, bashBin, ...args], {
		cwd: root,
		detached: true,
		windowsHide: true,
		stdio: "ignore",
		env: { ...process.env, PI_GATE_SUPERVISED: "1" },
	});
	if (!child.pid) {
		writeStatusDir(dir, { status: "failed", phase: "spawn", message: "failed to spawn bash", exitCode: 1 });
		appendEventDir(dir, { type: "failed", gate, message: "failed to spawn bash" });
		fail("failed to spawn background loop (is bash on PATH?)", 1);
	}
	child.on("error", (error) => {
		appendEventDir(dir, { type: "failed", gate, message: `spawn failed: ${error.message}` });
		writeStatusDir(dir, { gate, status: "failed", phase: "spawn", message: `spawn failed: ${error.message}`, exitCode: 1 });
	});
	child.unref();
	appendEventDir(dir, {
		type: isResume ? "loop_resume" : "loop_start",
		gate,
		message: isResume ? "loop resumed" : "loop started",
	});

	const result = {
		gate,
		status: "starting",
		pid: child.pid,
		stateDir: dir,
		log,
	};
	if (opts.json) process.stdout.write(`${JSON.stringify(result)}\n`);
	else {
		process.stdout.write(`gate-supervisor: started gate=${gate} pid=${child.pid}\n`);
		process.stdout.write(`gate-supervisor: state=${dir}\n`);
		process.stdout.write(`gate-supervisor: log=${log}\n`);
	}
}

function killTree(pid, force) {
	if (!pid) return;
	if (process.platform === "win32") {
		const args = ["/PID", String(pid), "/T"];
		if (force) args.push("/F");
		spawnSync("taskkill", args, { stdio: "ignore" });
		return;
	}
	for (const target of [-Number(pid), Number(pid)]) {
		try {
			process.kill(target, force ? "SIGKILL" : "SIGTERM");
			return;
		} catch {
			// try the next target
		}
	}
}

async function waitForTerminal(root, gate, timeoutSeconds, phase) {
	const deadline = Date.now() + timeoutSeconds * 1000;
	while (Date.now() <= deadline) {
		const dir = stateDir(root, gate, phase, true);
		const status = readStatusDir(dir);
		if (status && TERMINAL.has(status.status)) {
			// terminal status.json is written just before the final events.jsonl append and process exit;
			// wait briefly for the loop PID to exit so callers never observe a half-written transition.
			const pid = Number(status.pid);
			if (pid && isAlive(pid)) {
				const grace = Math.min(deadline, Date.now() + 2000);
				while (Date.now() < grace && isAlive(pid)) await sleep(100);
			}
			return readStatusDir(dir) ?? status;
		}
		await sleep(200);
	}
	return readStatusDir(stateDir(root, gate, phase, true));
}

async function main() {
	const { command, opts } = parseArgs(process.argv.slice(2));
	if (opts.help || command === "help") {
		usage();
		return;
	}
	const root = repoRoot();
	const phase = phaseFromOpts(root, opts);
	if (command === "status") {
		const gate = gateFromOpts(root, opts);
		const dir = stateDir(root, gate, phase, true);
		const status = readStatusDir(dir);
		const pending = pendingApprovals(root, gate);
		if (opts.json) {
			const events = readEventsDir(dir);
			const tail = Number(opts.tail ?? 5);
			process.stdout.write(
				`${JSON.stringify(
					{
						gate,
						stateDir: dir,
						status: status || null,
						alive: status?.pid ? isAlive(status.pid) : false,
						pendingApprovals: pending,
						events: Number.isFinite(tail) && tail > 0 ? events.slice(-tail) : events,
					},
					null,
					2,
				)}\n`,
			);
		} else {
			process.stdout.write(`${formatStatus(root, gate, status, pending, dir)}\n`);
		}
		return;
	}
	if (command === "events") {
		const gate = gateFromOpts(root, opts);
		const events = readEventsDir(stateDir(root, gate, phase, true));
		const limit = Number(opts.limit ?? 20);
		const selected = Number.isFinite(limit) && limit > 0 ? events.slice(-limit) : events;
		if (opts.json) {
			for (const event of selected) process.stdout.write(`${JSON.stringify(event)}\n`);
		} else {
			for (const event of selected) {
				const who = event.role ? `${event.role}${event.command ? `/${event.command}` : ""}` : "";
				const detail = [event.status, event.message].filter(Boolean).join(" — ");
				process.stdout.write(`${event.ts || "-"}  ${event.type || "?"}  ${who}  ${detail}\n`);
			}
		}
		return;
	}
	if (command === "start" || command === "resume") {
		const gate = gateFromOpts(root, opts);
		startLoop(root, gate, opts, command === "resume", phase);
		return;
	}
	if (command === "pause") {
		const gate = gateFromOpts(root, opts);
		const dir = stateDir(root, gate, phase, true);
		mkdirSync(dir, { recursive: true });
		writeFileSync(join(dir, "pause"), `${new Date().toISOString()}\n`, "utf8");
		appendEventDir(dir, { type: "pause_requested", gate, message: "pause requested by architect" });
		process.stdout.write(`gate-supervisor: pause requested for ${gate}; the loop will stop after the current step\n`);
		return;
	}
	if (command === "stop") {
		const gate = gateFromOpts(root, opts);
		const dir = stateDir(root, gate, phase, true);
		mkdirSync(dir, { recursive: true });
		writeFileSync(join(dir, "stop"), `${new Date().toISOString()}\n`, "utf8");
		appendEventDir(dir, { type: "stop_requested", gate, message: "stop requested by architect" });
		const status = readStatusDir(dir);
		const pid = status?.pid;
		if (pid && isAlive(pid)) {
			killTree(pid, false);
			let stopped = false;
			for (let i = 0; i < 25; i++) {
				await sleep(120);
				if (!isAlive(pid)) {
					stopped = true;
					break;
				}
			}
			if (!stopped) killTree(pid, true);
		}
		const after = readStatusDir(dir);
		if (after && !TERMINAL.has(after.status)) {
			writeStatusDir(dir, { status: "stopped", phase: "stopped", message: "stopped by architect" });
			appendEventDir(dir, { type: "stopped", gate, message: "stopped by architect" });
		}
		process.stdout.write(`gate-supervisor: stopped gate=${gate}\n`);
		return;
	}
	if (command === "wait") {
		const gate = gateFromOpts(root, opts);
		const timeout = Number(opts.timeout ?? 600);
		const status = await waitForTerminal(root, gate, Number.isFinite(timeout) ? timeout : 600, phase);
		if (opts.json) process.stdout.write(`${JSON.stringify(status, null, 2)}\n`);
		else if (!status) process.stdout.write(`gate-supervisor: no status for ${gate}\n`);
		else process.stdout.write(`${formatStatus(root, gate, status, pendingApprovals(root, gate), stateDir(root, gate, phase, true))}\n`);
		process.exit(status && TERMINAL.has(status.status) ? 0 : 1);
	}
	fail(`unknown command: ${command}`);
}

await main();
