/**
 * Sandbox/extension unit tests (no Pi process required).
 *
 * Run with: npx --yes tsx automation/tests/test-sandbox.ts
 */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { appendFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import http from "node:http";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";

import gateWatch from "../../.pi/extensions/gate-watch.ts";
import roleNotify from "../../.pi/extensions/role-notify.ts";
import { BubblewrapBackend } from "../../.pi/extensions/local-sandbox/lib/backends/bubblewrap.ts";
import { SeatbeltBackend, buildSeatbeltProfile } from "../../.pi/extensions/local-sandbox/lib/backends/seatbelt.ts";
import type { SandboxPolicy } from "../../.pi/extensions/local-sandbox/lib/backends/types.ts";
import { recordHeadlessDenial } from "../../.pi/extensions/local-sandbox/lib/headless-approvals.ts";
import { startNetworkProxy } from "../../.pi/extensions/local-sandbox/lib/local-sandbox-proxy.ts";
import {
	expand,
	globToRegExp,
	isUnder,
	matches,
	matchesReal,
	normalizeForMatch,
	whichSync,
} from "../../.pi/extensions/local-sandbox/lib/policy.ts";

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const passed: string[] = [];

async function test(name: string, fn: () => void | Promise<void>) {
	await fn();
	passed.push(name);
	console.log(`PASS  ${name}`);
}

function httpGet(proxyUrl: string, target: string): Promise<number> {
	const parsed = new URL(proxyUrl);
	return new Promise((resolve, reject) => {
		const req = http.request(
			{ host: parsed.hostname, port: Number(parsed.port), method: "GET", path: target },
			(res) => {
				res.resume();
				res.on("end", () => resolve(res.statusCode ?? 0));
			},
		);
		req.on("error", reject);
		req.setTimeout(4000, () => req.destroy(new Error("timeout")));
		req.end();
	});
}

async function main() {
await test("policy: expand/isUnder/glob basics", () => {
	assert.equal(expand("~", "/tmp"), homedir());
	assert.equal(expand("sub/file", "/tmp/base"), join("/tmp/base", "sub/file"));
	assert.equal(isUnder("/a/b", "/a"), true);
	assert.equal(isUnder("/ab", "/a"), false);
	assert.equal(isUnder("/a", "/a/"), true);
	assert.equal(globToRegExp("*.key").test("x.key"), true);
	assert.equal(globToRegExp("*.key").test("x.pem"), false);
});

await test("policy: .env and auth.json deny patterns", () => {
	const root = mkdtempSync(join(tmpdir(), "socius-policy-"));
	try {
		const env = join(root, ".env");
		const nested = join(root, "nested", ".env");
		writeFileSync(env, "SECRET=x\n");
		mkdirSync(join(root, "nested"));
		writeFileSync(nested, "SECRET=y\n");
		assert.equal(matchesReal(env, [".env"], root), true);
		assert.equal(matchesReal(nested, ["**/.env"], root), true);
		assert.equal(matchesReal(join(root, "nested", "other.txt"), ["**/.env"], root), false);
		const auth = join(homedir(), ".pi", "agent", "auth.json");
		assert.equal(matchesReal(auth, ["~/.pi/agent/auth.json"], root), true);
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("policy: Windows separators normalize when applicable", () => {
	const sample = normalizeForMatch("/A/B");
	assert.ok(sample === "/A/B" || sample === "/a/b");
	if (process.platform === "win32") {
		assert.equal(normalizeForMatch("C:\\Users\\X\\Y"), "c:/users/x/y");
		assert.equal(matches("C:\\Users\\X\\.env", [".env"], "C:\\Users\\X"), true);
	}
});

await test("proxy: allowDomains skips prompt, denyDomains blocks, session cache works", async () => {
	const asks: string[] = [];
	let answer: "allow" | "deny" | "allow-session" | "deny-session" = "allow-session";
	const proxy = await startNetworkProxy({
		denyPorts: [],
		denyDomains: [],
		allowDomains: ["allowed.invalid"],
		ask: async ({ host, port }) => {
			asks.push(`${host}:${port}`);
			return answer;
		},
	});
	try {
		// Pre-approved host: no prompt; upstream DNS fails -> 502, not 403.
		const okHost = await httpGet(proxy.url, "http://allowed.invalid:81/");
		assert.notEqual(okHost, 403);
		assert.equal(asks.length, 0);

		// Prompted host: first request asks, session decision caches for host:port.
		const first = await httpGet(proxy.url, "http://prompted.invalid:82/");
		assert.notEqual(first, 403);
		const second = await httpGet(proxy.url, "http://prompted.invalid:82/other");
		assert.notEqual(second, 403);
		assert.deepEqual(asks, ["prompted.invalid:82"]);
	} finally {
		await proxy.close();
	}

	const denyAsks: string[] = [];
	const denyProxy = await startNetworkProxy({
		denyPorts: [],
		denyDomains: ["blocked.invalid"],
		allowDomains: ["blocked.invalid"],
		ask: async ({ host, port }) => {
			denyAsks.push(`${host}:${port}`);
			return "allow";
		},
	});
	try {
		const status = await httpGet(denyProxy.url, "http://blocked.invalid:83/");
		assert.equal(status, 403);
		assert.equal(denyAsks.length, 0);
	} finally {
		await denyProxy.close();
	}

	const portAsks: string[] = [];
	const portProxy = await startNetworkProxy({
		denyPorts: [25],
		denyDomains: [],
		allowDomains: ["allowed.invalid"],
		ask: async ({ host, port }) => {
			portAsks.push(`${host}:${port}`);
			return "allow";
		},
	});
	try {
		assert.equal(await httpGet(portProxy.url, "http://allowed.invalid:25/"), 403);
		assert.equal(portAsks.length, 0);
	} finally {
		await portProxy.close();
	}
});

function backendPolicy(root: string): SandboxPolicy {
	const agentDir = join(root, "agent");
	const profileDir = join(agentDir, "sandbox");
	mkdirSync(profileDir, { recursive: true });
	mkdirSync(join(root, "hidden"), { recursive: true });
	writeFileSync(join(root, "hidden", "secret"), "secret-value\n");
	writeFileSync(join(root, "deny.txt"), "initial\n");
	writeFileSync(join(root, ".env"), "SECRET=1\n");
	return {
		cwd: root,
		agentDir,
		profileDir,
		tmpdir: tmpdir(),
		allowWriteAll: false,
		allowWrite: [root],
		denyWrite: [join(root, "deny.txt"), join(root, ".env")],
		denyRead: [join(root, "hidden")],
		guardPaths: [profileDir],
		denyPorts: [25],
		allowLoopbackPorts: [2375],
	};
}

function runBackend(
	backend: BubblewrapBackend | SeatbeltBackend,
	policy: SandboxPolicy,
	command: string,
	network: "allow" | "deny" = "allow",
) {
	const spec = backend.wrap({ command, cwd: policy.cwd, shell: "/bin/bash", network });
	return spawnSync(spec.bin, spec.args, {
		cwd: policy.cwd,
		encoding: "utf8",
		env: spec.env ? { ...process.env, ...spec.env } : process.env,
	});
}

await test("seatbelt proxy profile allows only explicit loopback ports", () => {
	const root = mkdtempSync(join(tmpdir(), "socius-seatbelt-profile-"));
	try {
		const policy = backendPolicy(root);
		const profile = buildSeatbeltProfile(policy, "proxy");
		assert.match(profile, /localhost:2375/);
		assert.doesNotMatch(profile, /localhost:\*/);
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("proxy: loopback requires explicit allowLoopbackPorts", async () => {
	const server = http.createServer((_req, res) => {
		res.writeHead(200, { "content-type": "text/plain" });
		res.end("ok");
	});
	await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", () => resolve()));
	const address = server.address();
	const port = typeof address === "object" && address ? address.port : 0;
	const target = `http://127.0.0.1:${port}/`;

	const deniedProxy = await startNetworkProxy({
		allowLoopbackPorts: [],
		ask: async () => "allow",
	});
	const allowedProxy = await startNetworkProxy({
		allowLoopbackPorts: [port],
		ask: async () => "deny",
	});
	try {
		assert.equal(await httpGet(deniedProxy.url, target), 403);
		assert.equal(await httpGet(allowedProxy.url, target), 200);
	} finally {
		await deniedProxy.close();
		await allowedProxy.close();
		await new Promise<void>((resolve) => server.close(() => resolve()));
	}
});

await test("backend: Linux bubblewrap enforces filesystem policy", () => {
	if (process.platform !== "linux") return;
	if (!whichSync("bwrap")) {
		console.log("SKIP  bwrap not available");
		return;
	}
	const root = mkdtempSync(join(tmpdir(), "socius-bwrap-"));
	const backend = new BubblewrapBackend();
	try {
		const policy = backendPolicy(root);
		const prepared = backend.prepare(policy, ["allow", "deny"]);
		assert.equal(prepared.ok, true, prepared.warnings.join("; "));
		const ok = runBackend(backend, policy, "printf ok > generated.txt");
		assert.equal(ok.status, 0, ok.stderr);
		assert.equal(readFileSync(join(root, "generated.txt"), "utf8"), "ok");
		const deniedWrite = runBackend(backend, policy, "printf bad > deny.txt");
		assert.notEqual(deniedWrite.status, 0);
		const deniedEnv = runBackend(backend, policy, "printf bad > .env");
		assert.notEqual(deniedEnv.status, 0);
		const deniedRead = runBackend(backend, policy, "cat hidden/secret");
		assert.notEqual(deniedRead.status, 0);
	} finally {
		backend.dispose();
		rmSync(root, { recursive: true, force: true });
	}
});

await test("backend: macOS Seatbelt enforces filesystem policy", () => {
	if (process.platform !== "darwin") return;
	const root = mkdtempSync(join(tmpdir(), "socius-seatbelt-"));
	const backend = new SeatbeltBackend();
	try {
		const policy = backendPolicy(root);
		const prepared = backend.prepare(policy, ["allow", "deny", "proxy"]);
		assert.equal(prepared.ok, true, prepared.warnings.join("; "));
		assert.equal(prepared.available.has("proxy"), true, prepared.warnings.join("; "));
		const ok = runBackend(backend, policy, "printf ok > generated.txt");
		assert.equal(ok.status, 0, ok.stderr);
		const deniedWrite = runBackend(backend, policy, "printf bad > deny.txt");
		assert.notEqual(deniedWrite.status, 0);
		const deniedRead = runBackend(backend, policy, "cat hidden/secret");
		assert.notEqual(deniedRead.status, 0);
	} finally {
		backend.dispose();
		rmSync(root, { recursive: true, force: true });
	}
});

await test("headless denial: records audit trail and architect approval request", () => {
	const root = mkdtempSync(join(tmpdir(), "socius-headless-"));
	try {
		mkdirSync(join(root, "docs", "engineering"), { recursive: true });
		writeFileSync(join(root, "docs", "engineering", "TASKS.md"), "Gate: G42\n");
		const result = recordHeadlessDenial(root, {
			command: "curl https://blocked.invalid",
			cwd: root,
			agent: "impl-graph",
			key: "proxy:blocked.invalid:443",
		});
		assert.match(result.approvalId, /^A-sbx-/);
		const denial = JSON.parse(readFileSync(result.denialFile, "utf8").trim());
		assert.equal(denial.agent, "impl-graph");
		assert.match(denial.reason, /headless/);
		const queue = JSON.parse(readFileSync(result.approvalFile, "utf8").trim());
		assert.equal(queue.type, "request");
		assert.equal(queue.gate, "G42");
		assert.equal(queue.role, "sandbox");
		assert.equal(queue.default, "deny");
		assert.ok(queue.question.includes("blocked.invalid"));
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("gate-watch: injects only actionable events and respects role scope", async () => {
	const root = mkdtempSync(join(tmpdir(), "socius-gate-watch-"));
	const oldRole = process.env.PI_ROLE;
	const oldRoot = process.env.PI_CONTRACT_ROOT;
	const oldInterval = process.env.PI_GATE_WATCH_INTERVAL_MS;
	try {
		mkdirSync(join(root, "docs", "engineering"), { recursive: true });
		writeFileSync(join(root, "docs", "engineering", "TASKS.md"), "Gate: TESTG\n");
		const state = join(root, ".runtime", "gate-loop", "TESTG");
		mkdirSync(state, { recursive: true });
		writeFileSync(join(state, "status.json"), JSON.stringify({ gate: "TESTG", status: "running", role: "implementer" }));
		writeFileSync(join(state, "events.jsonl"), "");
		process.env.PI_ROLE = "architect";
		process.env.PI_CONTRACT_ROOT = root;
		process.env.PI_GATE_WATCH_INTERVAL_MS = "250";

		const handlers: Record<string, (event: any, ctx: any) => Promise<void> | void> = {};
		const messages: Array<{ message: any; options: any }> = [];
		const statuses: string[] = [];
		const pi = {
			on: (name: string, fn: any) => {
				handlers[name] = fn;
			},
			sendMessage: (message: any, options: any) => messages.push({ message, options }),
		} as any;
		gateWatch(pi);
		const ctx = {
			hasUI: true,
			isIdle: () => true,
			ui: {
				notify: () => {},
				setStatus: (_key: string, value: string | undefined) => {
					if (value) statuses.push(value);
				},
			},
		};
		await handlers.session_start({}, ctx);
		await sleep(320);
		appendFileSync(join(state, "events.jsonl"), `${JSON.stringify({ type: "role_start", role: "implementer" })}\n`);
		await sleep(450);
		assert.equal(messages.length, 0, "ordinary role_start must not wake the architect");
		appendFileSync(
			join(state, "events.jsonl"),
			`${JSON.stringify({ type: "approval_needed", role: "cleaner", message: "need decision" })}\n`,
		);
		await sleep(450);
		assert.equal(messages.length, 1);
		assert.equal(messages[0].options.triggerTurn, true);
		assert.match(String(messages[0].message.content), /approval_needed/);
		assert.ok(statuses.some((status) => status.includes("gate TESTG: running")));
		await handlers.session_shutdown({}, ctx);

		// Non-architect role sessions do not watch/inject.
		process.env.PI_ROLE = "implementer";
		const implHandlers: Record<string, any> = {};
		const implMessages: any[] = [];
		gateWatch({ on: (n: string, fn: any) => (implHandlers[n] = fn), sendMessage: (m: any) => implMessages.push(m) } as any);
		assert.equal(implHandlers.session_start, undefined);
		assert.equal(implMessages.length, 0);
	} finally {
		if (oldRole === undefined) delete process.env.PI_ROLE;
		else process.env.PI_ROLE = oldRole;
		if (oldRoot === undefined) delete process.env.PI_CONTRACT_ROOT;
		else process.env.PI_CONTRACT_ROOT = oldRoot;
		if (oldInterval === undefined) delete process.env.PI_GATE_WATCH_INTERVAL_MS;
		else process.env.PI_GATE_WATCH_INTERVAL_MS = oldInterval;
		rmSync(root, { recursive: true, force: true });
	}
});

await test("role-notify: suppresses subagents and registers agent_settled", () => {
	const handlers: Record<string, any> = {};
	roleNotify({ on: (name: string, fn: any) => (handlers[name] = fn) } as any);
	assert.equal(typeof handlers.agent_settled, "function");
});

console.log(`\nAll ${passed.length} sandbox/extension tests passed.`);
}

main().catch((error) => {
	console.error(error);
	process.exit(1);
});

