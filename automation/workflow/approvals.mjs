#!/usr/bin/env node
/**
 * Gate-scoped approval queue for the socius-engine workflow.
 *
 * Non-architect roles request decisions; the architect answers them. The queue is
 * operational state under .runtime/approvals/<gate>.jsonl (shared by worktrees,
 * gitignored) so it never pollutes the audited branch.
 *
 * Usage:
 *   automation/workflow/approvals.mjs request --role cleaner --question "Delete helper?" \
 *       [--options "yes,no"] [--default no] [--blocking] [--context "..."] [--id A-1]
 *   automation/workflow/approvals.mjs answer --id A-1 --decision "no" --by architect [--note "..."]
 *       (--by is required unless PI_ROLE=architect; non-architect roles are refused)
 *   automation/workflow/approvals.mjs list [--gate D23] [--status pending|answered|all] [--json]
 *   automation/workflow/approvals.mjs pending [--gate D23] [--json]
 *   automation/workflow/approvals.mjs get --id A-1 [--json]
 *   automation/workflow/approvals.mjs merge-approve --branch feature/x --commit <sha> --by human \
 *       [--gate D23] [--note "..."]
 *   automation/workflow/approvals.mjs merge-check --branch feature/x --commit <sha> [--id M-1] [--json]
 *
 * The current gate defaults to the Gate: header in docs/engineering/TASKS.md.
 */
import { execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, isAbsolute, join, resolve } from "node:path";

function fail(message, code = 2) {
	process.stderr.write(`approvals: ${message}\n`);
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

function activeGate(root) {
	const tasks = join(root, "docs", "engineering", "TASKS.md");
	if (!existsSync(tasks)) return "";
	const line = readFileSync(tasks, "utf8")
		.split(/\r?\n/)
		.find((entry) => entry.startsWith("Gate:"));
	if (!line) return "";
	return line.replace(/^Gate:\s*/, "").replace(/\s*\(merged\).*$/, "").trim();
}

function branchHead(root, branch) {
	try {
		return execFileSync("git", ["rev-parse", "--verify", `refs/heads/${branch}^{commit}`], {
			cwd: root,
			encoding: "utf8",
			stdio: ["ignore", "pipe", "ignore"],
		}).trim();
	} catch {
		return "";
	}
}

function resolveCommit(root, input) {
	try {
		return execFileSync("git", ["rev-parse", "--verify", `${input}^{commit}`], {
			cwd: root,
			encoding: "utf8",
			stdio: ["ignore", "pipe", "ignore"],
		}).trim();
	} catch {
		return "";
	}
}

function queueFile(root, gate) {
	const safe = String(gate || "no-gate").replace(/[^\w.-]+/g, "_");
	mkdirSync(join(root, ".runtime", "approvals"), { recursive: true });
	return join(root, ".runtime", "approvals", `${safe}.jsonl`);
}

function parseArgs(argv) {
	const command = argv[0] && !argv[0].startsWith("-") ? argv[0] : "list";
	const start = argv[0] && !argv[0].startsWith("-") ? 1 : 0;
	const opts = {};
	const positionals = [];
	for (let i = start; i < argv.length; i++) {
		const arg = argv[i];
		if (!arg.startsWith("--")) {
			positionals.push(arg);
			continue;
		}
		const key = arg.slice(2);
		const eq = key.indexOf("=");
		if (eq !== -1) {
			opts[key.slice(0, eq)] = key.slice(eq + 1);
			continue;
		}
		if (["blocking", "json", "all", "help"].includes(key)) {
			opts[key] = true;
			continue;
		}
		opts[key] = argv[++i] ?? "";
	}
	return { command, opts, positionals };
}

function readEvents(file) {
	if (!existsSync(file)) return [];
	const events = [];
	for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
		if (!line.trim()) continue;
		try {
			const parsed = JSON.parse(line);
			if (parsed && typeof parsed === "object" && typeof parsed.type === "string") events.push(parsed);
		} catch {
			// ignore corrupt lines rather than losing the queue
		}
	}
	return events;
}

function fold(events) {
	const records = new Map();
	for (const event of events) {
		if (event.type === "request" && event.id) {
			records.set(event.id, {
				id: event.id,
				gate: event.gate,
				role: event.role,
				question: event.question,
				options: event.options ?? [],
				default: event.default ?? null,
				blocking: Boolean(event.blocking),
				context: event.context ?? "",
				createdAt: event.createdAt,
				status: "pending",
				decision: null,
				answeredAt: null,
				answeredBy: null,
				note: null,
			});
		} else if (event.type === "answer" && event.id && records.has(event.id)) {
			const record = records.get(event.id);
			record.status = "answered";
			record.decision = event.decision ?? "";
			record.answeredAt = event.at;
			record.answeredBy = event.by ?? "architect";
			record.note = event.note ?? null;
		}
	}
	return [...records.values()];
}

function append(file, event) {
	appendFileSync(file, `${JSON.stringify(event)}\n`, "utf8");
}

function summaryLine(record) {
	const opts = record.options?.length ? ` [${record.options.join(" | ")}]` : "";
	const state =
		record.status === "answered"
			? `ANSWERED by ${record.answeredBy}: ${record.decision}`
			: `PENDING${record.blocking ? " (blocking)" : ""}`;
	return `${record.id}  ${state}  role=${record.role}  ${record.question}${opts}`;
}

function main() {
	const { command, opts } = parseArgs(process.argv.slice(2));
	if (opts.help || command === "help") {
		process.stdout.write(readFileSync(new URL(import.meta.url), "utf8").split("*/")[0].replace(/^\/\*\*\n?/, ""));
		return;
	}

	const root = repoRoot();
	const gate = opts.gate || process.env.PI_GATE || activeGate(root);
	if (!gate) fail("no gate: pass --gate or set Gate: in docs/engineering/TASKS.md");
	const file = queueFile(root, gate);

	if (command === "request") {
		const role = opts.role || process.env.PI_ROLE;
		const question = opts.question || "";
		if (!role) fail("request needs --role");
		if (!question) fail("request needs --question");
		const id = opts.id || `A-${Date.now().toString(36)}-${randomBytes(2).toString("hex")}`;
		const options =
			opts.options === undefined
				? []
				: String(opts.options)
						.split(",")
						.map((value) => value.trim())
						.filter(Boolean);
		const event = {
			type: "request",
			id,
			gate,
			role,
			question,
			options,
			default: opts.default ?? null,
			blocking: Boolean(opts.blocking),
			context: opts.context ?? "",
			createdAt: new Date().toISOString(),
		};
		append(file, event);
		if (opts.json) process.stdout.write(`${JSON.stringify(event)}\n`);
		else process.stdout.write(`${id}\n`);
		return;
	}

	if (command === "answer") {
		const id = opts.id || "";
		const decision = opts.decision || "";
		if (!id) fail("answer needs --id");
		if (!decision) fail("answer needs --decision");
		const by = opts.by || process.env.PI_ROLE;
		if (!by) fail("answer requires --by architect (or PI_ROLE=architect)");
		if (by !== "architect") fail(`only the architect may answer approvals (got --by ${by})`);
		const record = fold(readEvents(file)).find((entry) => entry.id === id);
		if (!record) fail(`unknown approval id: ${id}`, 1);
		const event = {
			type: "answer",
			id,
			gate,
			decision,
			by,
			note: opts.note ?? null,
			at: new Date().toISOString(),
		};
		append(file, event);
		if (opts.json) process.stdout.write(`${JSON.stringify(event)}\n`);
		else process.stdout.write(`${id} answered: ${decision}\n`);
		return;
	}

	if (command === "merge-approve") {
		if ((opts.by || "") !== "human") {
			fail("merge-approve requires --by human (explicit human approval; architect/roles may not self-approve)");
		}
		const branch = opts.branch || "";
		const input = opts.commit || "";
		if (!branch) fail("merge-approve needs --branch");
		if (!input) fail("merge-approve needs --commit");
		const head = branchHead(root, branch);
		if (!head) fail(`branch not found: ${branch}`, 1);
		const commit = resolveCommit(root, input);
		if (!commit) fail(`commit not found: ${input}`, 1);
		if (commit !== head) {
			fail(`commit ${commit} is not current HEAD ${head} of ${branch}; approval would be stale`, 1);
		}
		const id = opts.id || `M-${Date.now().toString(36)}-${randomBytes(2).toString("hex")}`;
		const event = {
			type: "merge-approval",
			id,
			gate,
			branch,
			commit,
			by: "human",
			note: opts.note ?? null,
			at: new Date().toISOString(),
		};
		append(file, event);
		if (opts.json) process.stdout.write(`${JSON.stringify(event)}
`);
		else process.stdout.write(`${id}
`);
		return;
	}

	if (command === "merge-check") {
		const branch = opts.branch || "";
		const input = opts.commit || "";
		if (!branch) fail("merge-check needs --branch");
		if (!input) fail("merge-check needs --commit");
		const wanted = resolveCommit(root, input) || input;
		const id = opts.id || "";
		const matches = readEvents(file).filter((event) => {
			if (event.type !== "merge-approval") return false;
			if (event.gate !== gate) return false;
			if (event.branch !== branch) return false;
			if (event.commit !== wanted) return false;
			if (event.by !== "human") return false;
			if (id && event.id !== id) return false;
			return true;
		});
		if (matches.length === 0) {
			fail(
				`no matching human merge approval for gate ${gate}, branch ${branch}, commit ${wanted}${id ? ` (id ${id})` : ""}`,
				1,
			);
		}
		const latest = matches[matches.length - 1];
		if (opts.json) process.stdout.write(`${JSON.stringify(latest, null, 2)}
`);
		else process.stdout.write(`${latest.id} approved by ${latest.by} for ${latest.branch}@${latest.commit}
`);
		return;
	}

	const records = fold(readEvents(file));
	const statusFilter = opts.status || (command === "pending" ? "pending" : "all");
	const filtered = records.filter((record) => {
		if (opts.all) return true;
		return statusFilter === "all" || record.status === statusFilter;
	});

	if (command === "get") {
		const id = opts.id || "";
		if (!id) fail("get needs --id");
		const record = records.find((entry) => entry.id === id);
		if (!record) fail(`unknown approval id: ${id}`, 1);
		if (opts.json) process.stdout.write(`${JSON.stringify(record, null, 2)}\n`);
		else process.stdout.write(`${summaryLine(record)}\n`);
		return;
	}

	if (command === "list" || command === "pending") {
		if (opts.json) {
			process.stdout.write(`${JSON.stringify(filtered, null, 2)}\n`);
			return;
		}
		if (filtered.length === 0) {
			process.stdout.write(`approvals: none (${statusFilter}, gate ${gate})\n`);
			return;
		}
		process.stdout.write(`approvals (${statusFilter}, gate ${gate}):\n`);
		for (const record of filtered) process.stdout.write(`  ${summaryLine(record)}\n`);
		return;
	}

	fail(`unknown command: ${command}`);
}

main();
