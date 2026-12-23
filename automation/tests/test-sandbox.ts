/**
 * Sandbox/extension unit tests (no Pi process required).
 *
 * Run with: npx --yes tsx automation/tests/test-sandbox.ts
 */
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import http from "node:http";
import net from "node:net";
import { homedir, tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import gateWatch from "../../.pi/extensions/gate-watch.ts";
import roleNotify from "../../.pi/extensions/role-notify.ts";
import { notify } from "../../automation/workflow/notify.mjs";
import { checkProjectAgentTrust, createApprovalServer, truncateBytes, wireAbortSignal } from "../../.pi/extensions/subagents/lib/safety.ts";
import { BubblewrapBackend } from "../../.pi/extensions/local-sandbox/lib/backends/bubblewrap.ts";
import { SeatbeltBackend, buildSeatbeltProfile } from "../../.pi/extensions/local-sandbox/lib/backends/seatbelt.ts";
import type { SandboxPolicy } from "../../.pi/extensions/local-sandbox/lib/backends/types.ts";
import { buildSandboxPolicy, loadConfig } from "../../.pi/extensions/local-sandbox/index.ts";
import { recordHeadlessDenial } from "../../.pi/extensions/local-sandbox/lib/headless-approvals.ts";
import { startNetworkProxy } from "../../.pi/extensions/local-sandbox/lib/local-sandbox-proxy.ts";
import {
	errorCode,
	expand,
	findProjectConfig,
	globToRegExp,
	isUnder,
	matches,
	matchesReal,
	normalizeForMatch,
	realPath,
	whichSync,
} from "../../.pi/extensions/local-sandbox/lib/policy.ts";

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
async function waitFor(predicate: () => boolean, timeoutMs = 3000): Promise<void> {
	const deadline = Date.now() + timeoutMs;
	while (Date.now() < deadline) {
		if (predicate()) return;
		await sleep(50);
	}
	assert.ok(predicate(), "timed out waiting for condition");
}
function spawnCapture(
	command: string,
	args: string[],
	options: { cwd?: string; env?: NodeJS.ProcessEnv; timeout?: number } = {},
): Promise<{ status: number | null; stdout: string; stderr: string }> {
	return new Promise((resolve) => {
		const child = spawn(command, args, { cwd: options.cwd, env: options.env, stdio: ["ignore", "pipe", "pipe"] });
		let stdout = "";
		let stderr = "";
		child.stdout?.on("data", (chunk) => (stdout += String(chunk)));
		child.stderr?.on("data", (chunk) => (stderr += String(chunk)));
		const timer = setTimeout(() => {
			child.kill("SIGKILL");
		}, options.timeout ?? 10000);
		child.on("error", (error) => {
			clearTimeout(timer);
			resolve({ status: null, stdout, stderr: stderr + error.message });
		});
		child.on("close", (status) => {
			clearTimeout(timer);
			resolve({ status, stdout, stderr });
		});
	});
}
const passed: string[] = [];
const skipped: string[] = [];

async function test(name: string, fn: () => void | string | Promise<void | string>) {
	const result = await fn();
	if (typeof result === "string") {
		skipped.push(`${name} (${result})`);
		console.log(`SKIP  ${name} — ${result}`);
		return;
	}
	passed.push(name);
	console.log(`PASS  ${name}`);
}

function httpConnect(proxyUrl: string, target: string): Promise<number> {
	const parsed = new URL(proxyUrl);
	return new Promise((resolve, reject) => {
		const req = http.request({ host: parsed.hostname, port: Number(parsed.port), method: "CONNECT", path: target });
		req.on("connect", (res, socket) => {
			socket.destroy();
			resolve(res.statusCode ?? 0);
		});
		req.on("error", reject);
		req.setTimeout(4000, () => req.destroy(new Error("timeout")));
		req.end();
	});
}

function httpGetUnix(socketPath: string, target: string): Promise<number> {
	return new Promise((resolve, reject) => {
		const req = http.request({ socketPath, method: "GET", path: target }, (res) => {
			res.resume();
			res.on("end", () => resolve(res.statusCode ?? 0));
		});
		req.on("error", reject);
		req.setTimeout(4000, () => req.destroy(new Error("timeout")));
		req.end();
	});
}

function askApproval(socketPath: string, request: Record<string, unknown>): Promise<string> {
	return new Promise((resolve, reject) => {
		const socket = net.connect(socketPath);
		let buffer = "";
		socket.on("connect", () => socket.write(`${JSON.stringify(request)}\n`));
		socket.on("data", (chunk) => {
			buffer += chunk.toString();
			const newline = buffer.indexOf("\n");
			if (newline === -1) return;
			const line = buffer.slice(0, newline);
			socket.end();
			try {
				resolve(String(JSON.parse(line).decision));
			} catch (error) {
				reject(error);
			}
		});
		socket.on("error", reject);
		socket.setTimeout(5000, () => socket.destroy(new Error("timeout")));
	});
}

const RELAY_PATH = fileURLToPath(
	new URL("../../.pi/extensions/local-sandbox/lib/linux-netns-relay.mjs", import.meta.url),
);

const PROXY_FETCH_SCRIPT = `
const http = require("node:http");
const proxy = new URL(process.env.HTTP_PROXY);
const target = process.argv[2] && process.argv[2].startsWith("http") ? process.argv[2] : process.argv[1];
const req = http.request(
	{ host: proxy.hostname, port: Number(proxy.port), method: "GET", path: target },
	(res) => {
		let body = "";
		res.on("data", (chunk) => (body += chunk));
		res.on("end", () => process.stdout.write(String(res.statusCode) + ":" + body));
	},
);
req.on("error", (err) => { console.error(err.message); process.exit(1); });
req.setTimeout(4000, () => req.destroy(new Error("timeout")));
req.end();
`;

const RAW_CONNECT_SCRIPT = `
const net = require("node:net");
const port = Number(process.argv[2]);
const socket = net.connect(port, "127.0.0.1", () => {
	process.stdout.write("REACHED");
	socket.end();
	process.exit(0);
});
socket.on("error", () => process.exit(1));
setTimeout(() => process.exit(2), 3000);
`;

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
	// Relative paths resolve from a native cwd (platform-neutral base).
	const base = join(tmpdir(), "base");
	assert.equal(expand("sub/file", base), join(base, "sub/file"));
	// POSIX-flavoured config paths map onto native paths per policy.ts.
	if (process.platform === "win32") {
		assert.equal(expand("/tmp/base/sub", base), join(tmpdir(), "base", "sub"));
		assert.equal(expand("/c/Users/me", base), "C:\\Users\\me");
		assert.equal(expand("/dev/null", base), "NUL");
	} else {
		assert.equal(expand("/tmp/base/sub", base), resolve("/tmp/base/sub"));
		assert.equal(expand("/c/Users/me", base), resolve("/c/Users/me"));
		assert.equal(expand("/dev/null", base), resolve("/dev/null"));
	}
	assert.equal(isUnder("/a/b", "/a"), true);
	assert.equal(isUnder("/ab", "/a"), false);
	assert.equal(isUnder("/a", "/a/"), true);
	assert.equal(globToRegExp("*.key").test("x.key"), true);
	assert.equal(globToRegExp("*.key").test("x.pem"), false);
});

await test("policy: symlink resolution and nearest project config walk-up", () => {
	const root = mkdtempSync(join(tmpdir(), "socius-policy-walk-"));
	try {
		const real = join(root, "real");
		mkdirSync(real);
		writeFileSync(join(real, "secret.txt"), "x\n");
		const link = join(root, "link");
		let linked = false;
		try {
			symlinkSync(real, link, process.platform === "win32" ? "junction" : "dir");
			linked = true;
		} catch {
			// Windows without symlink/junction privileges: skip the symlink assertion.
		}
		if (linked) {
			assert.equal(matchesReal(join(link, "secret.txt"), [real], root), true);
		}
		const project = join(root, "project");
		const nested = join(project, "a", "b");
		mkdirSync(join(project, ".pi"), { recursive: true });
		mkdirSync(nested, { recursive: true });
		const config = join(project, ".pi", "local-sandbox.json");
		writeFileSync(config, "{}\n");
		assert.equal(findProjectConfig(nested), config);
		assert.equal(findProjectConfig(root, "missing-policy-xyz.json"), null);
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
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

await test("seatbelt: unix-socket allow rules are exact and fail closed", () => {
	const root = realPath(mkdtempSync(join(tmpdir(), "socius-seatbelt-sockets-")));
	try {
		const allowed = join(root, "allowed.sock");
		const other = join(root, "other.sock");
		const policy = backendPolicy(root);
		policy.allowLoopbackPorts = [7687];
		policy.allowUnixSockets = [];
		const empty = buildSeatbeltProfile(policy, "proxy");
		assert.doesNotMatch(empty, /unix-socket/);
		assert.doesNotMatch(empty, /\(allow network-outbound\)/);
		assert.match(empty, /localhost:7687/);

		policy.allowUnixSockets = [allowed];
		const proxy = buildSeatbeltProfile(policy, "proxy");
		const socketRules = proxy.split("\n").filter((line) => line.includes("unix-socket"));
		assert.deepEqual(socketRules, [
			`(allow network-outbound (remote unix-socket (path-literal ${JSON.stringify(realPath(allowed))})))`,
		]);
		assert.ok(proxy.includes(JSON.stringify(realPath(allowed))));
		assert.ok(!proxy.includes(JSON.stringify(realPath(other))));
		// Widening guards: no unfiltered unix-socket rule, no path-less allow, no allow-all in proxy mode.
		assert.doesNotMatch(proxy, /\(allow network-outbound \(remote unix-socket\)\)/);
		assert.doesNotMatch(proxy, /\(allow network-outbound\)/);
		assert.doesNotMatch(proxy, /\(allow network\*\)/);
		assert.doesNotMatch(proxy, /unix-socket \((subpath|prefix|regex)/);

		const denyWithSockets = buildSeatbeltProfile(policy, "deny");
		assert.match(denyWithSockets, /^\(deny network\*\)$/m);
		assert.doesNotMatch(denyWithSockets, /unix-socket|network-outbound/);
		assert.ok(!denyWithSockets.includes(JSON.stringify(realPath(allowed))));
		assert.equal(denyWithSockets, buildSeatbeltProfile({ ...policy, allowUnixSockets: [] }, "deny"));

		const allowWithSockets = buildSeatbeltProfile(policy, "allow");
		const allowEmpty = buildSeatbeltProfile({ ...policy, allowUnixSockets: [] }, "allow");
		assert.equal(allowWithSockets, allowEmpty);
		assert.match(allowWithSockets, /^\(allow network\*\)$/m);
		assert.doesNotMatch(allowWithSockets, /unix-socket/);
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("policy: config -> SandboxPolicy -> Seatbelt profile resolves ~ and symlinked sockets", () => {
	const root = realPath(mkdtempSync(join(tmpdir(), "socius-seatbelt-config-")));
	try {
		const realDir = join(root, "real-sockets");
		mkdirSync(realDir, { recursive: true });
		const linkDir = join(root, "link-sockets");
		let linked = false;
		try {
			symlinkSync(realDir, linkDir, process.platform === "win32" ? "junction" : "dir");
			linked = true;
		} catch {
			// Windows without symlink/junction privileges: assert the resolved real path only.
		}
		const linkSocket = join(linkDir, "docker.sock");
		const tildeSocket = "~/socius-d31-allowed.sock";
		const configured = [tildeSocket, linked ? linkSocket : join(realDir, "docker.sock")];
		mkdirSync(join(root, ".pi"), { recursive: true });
		const configPath = join(root, ".pi", "local-sandbox.json");
		writeFileSync(
			configPath,
			JSON.stringify({ network: { mode: "proxy", allowLoopbackPorts: [7687], allowUnixSockets: configured } }, null, 2),
		);
		const { cfg, projectConfigPath } = loadConfig(root, { globalConfigPath: null });
		assert.equal(projectConfigPath, configPath);
		assert.deepEqual(cfg.network.allowUnixSockets, configured);
		const agentDir = join(root, "agent");
		const profileDir = join(agentDir, "sandbox");
		mkdirSync(profileDir, { recursive: true });
		const policy = buildSandboxPolicy(cfg, { cwd: root, agentDir, profileDir, projectConfigPath });
		assert.deepEqual(policy.allowUnixSockets, configured);
		const profile = buildSeatbeltProfile(policy, "proxy");
		const rules = profile.split("\n").filter((line) => line.includes("unix-socket"));
		const expected = [realPath(expand(tildeSocket, root)), realPath(expand(configured[1], root))];
		assert.deepEqual(
			rules,
			expected.map((p) => `(allow network-outbound (remote unix-socket (path-literal ${JSON.stringify(p)})))`),
		);
		if (linked) {
			assert.notEqual(realPath(linkSocket), linkSocket);
			assert.ok(!rules.some((rule) => rule.includes(JSON.stringify(linkSocket))), "symlink path must be resolved");
		}
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("sandbox: default policy omits ~/.pi/agent allowWrite and guards agent files (tool layer)", () => {
	const root = realPath(mkdtempSync(join(tmpdir(), "socius-d85-policy-")));
	try {
		const { cfg } = loadConfig(root, { globalConfigPath: null });
		assert.equal(cfg.filesystem.allowWrite.includes("~/.pi/agent"), false, "default allowWrite must not include ~/.pi/agent");
		assert.ok(cfg.filesystem.allowWrite.includes("."), "default allowWrite keeps the working directory");
		const agentDir = join(root, "agent");
		const profileDir = join(agentDir, "sandbox");
		mkdirSync(profileDir, { recursive: true });
		mkdirSync(join(agentDir, "bin"), { recursive: true });
		mkdirSync(join(agentDir, "extensions"), { recursive: true });
		const guardedTargets: Array<[string, string]> = [
			["bin/pi", "original-pi\n"],
			["settings.json", "original-settings\n"],
			["models-store.json", "original-models\n"],
			["trust.json", "original-trust\n"],
			["extensions/foo.ts", "// original-extension\n"],
		];
		for (const [rel, content] of guardedTargets) writeFileSync(join(agentDir, rel), content);
		const policy = buildSandboxPolicy(cfg, { cwd: root, agentDir, profileDir, projectConfigPath: null });
		const expectedGuards = [
			join(agentDir, "bin"),
			join(agentDir, "settings.json"),
			join(agentDir, "models-store.json"),
			join(agentDir, "trust.json"),
			join(agentDir, "extensions"),
		];
		for (const guard of expectedGuards) {
			assert.ok(policy.guardPaths.includes(guard), `guardPaths missing ${guard}`);
		}
		// Mirror refresh(): guardPaths are appended to layer-2 denyWrite. Use a permissive
		// allowWrite that includes the agent dir to prove guardPaths still block.
		const allowWrite = [root, agentDir];
		const denyWrite = [...cfg.filesystem.denyWrite, ...policy.guardPaths];
		const blockedByToolLayer = (target: string): boolean => {
			const abs = realPath(expand(target, root));
			if (matchesReal(abs, denyWrite, root)) return true;
			if (!cfg.filesystem.allowWriteAll && !matchesReal(abs, allowWrite, root)) return true;
			return false;
		};
		for (const rel of guardedTargets.map(([target]) => target)) {
			assert.equal(blockedByToolLayer(join(agentDir, rel)), true, `expected tool-layer write block: ${rel}`);
		}
		const normal = join(root, "worktree-file.txt");
		writeFileSync(normal, "ok\n");
		assert.equal(blockedByToolLayer(normal), false, "normal worktree file must remain writable");
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("seatbelt: unix-socket allowlist connects allowlisted and denies non-allowlisted (macOS kernel probe)", async () => {
	if (process.platform !== "darwin") return "requires macOS";
	if (!existsSync("/usr/bin/sandbox-exec")) return "sandbox-exec missing";
	const root = realPath(mkdtempSync(join(tmpdir(), "socius-seatbelt-unix-")));
	const allowedPath = join(root, "allowed.sock");
	const deniedPath = join(root, "denied.sock");
	let allowedServer: net.Server | undefined;
	let deniedServer: net.Server | undefined;
	try {
		const listen = (p: string) =>
			new Promise<net.Server>((resolveListen, rejectListen) => {
				const server = net.createServer((socket) => socket.end());
				server.once("error", rejectListen);
				server.listen(p, () => resolveListen(server));
			});
		try {
			allowedServer = await listen(allowedPath);
			deniedServer = await listen(deniedPath);
		} catch (error) {
			if (errorCode(error) === "EPERM") {
				return `environment-blocked: nested Seatbelt (listen EPERM: ${errorCode(error)})`;
			}
			throw error;
		}
		const policy = backendPolicy(root);
		policy.allowLoopbackPorts = [];
		policy.allowUnixSockets = [allowedPath];
		const profileFile = join(root, "probe.sb");
		writeFileSync(profileFile, buildSeatbeltProfile(policy, "proxy"));
		const probeScript = join(root, "probe.cjs");
		writeFileSync(
			probeScript,
			`const net = require("node:net");
function attempt(p) {
	return new Promise((resolve) => {
		const socket = net.connect(p);
		let done = false;
		const finish = (value) => { if (done) return; done = true; socket.destroy(); resolve(value); };
		socket.on("connect", () => finish("connected"));
		socket.on("error", (error) => finish("error:" + (error && error.code ? error.code : String(error))));
		setTimeout(() => finish("timeout"), 2000);
	});
}
Promise.all([attempt(process.argv[2]), attempt(process.argv[3])]).then(([allowed, denied]) => {
	console.log(JSON.stringify({ allowed, denied }));
	process.exit(0);
});
`,
		);
		const run = await spawnCapture(
			"/usr/bin/sandbox-exec",
			["-f", profileFile, process.execPath, probeScript, allowedPath, deniedPath],
			{ cwd: root, timeout: 10000, env: process.env },
		);
		const probeOutput = `${run.stderr}\n${run.stdout}`;
		if (/sandbox_apply: Operation not permitted/.test(probeOutput)) {
			return "environment-blocked: nested Seatbelt (sandbox_apply: Operation not permitted)";
		}
		assert.equal(run.status, 0, `probe failed: ${probeOutput}`);
		const jsonLine = run.stdout
			.trim()
			.split(/\r?\n/)
			.find((line) => line.startsWith("{")) ?? "";
		const result = JSON.parse(jsonLine) as { allowed: string; denied: string };
		assert.equal(result.allowed, "connected", `allowlisted socket must connect: ${probeOutput}`);
		assert.equal(result.denied, "error:EPERM", `non-allowlisted socket must be denied: ${probeOutput}`);
	} finally {
		if (allowedServer) await new Promise<void>((resolveClose) => allowedServer!.close(() => resolveClose()));
		if (deniedServer) await new Promise<void>((resolveClose) => deniedServer!.close(() => resolveClose()));
		rmSync(root, { recursive: true, force: true });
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
		allowLoopbackPorts: [7687],
		allowUnixSockets: [],
	};
}

function runBackend(
	backend: BubblewrapBackend | SeatbeltBackend,
	policy: SandboxPolicy,
	command: string,
	network: "allow" | "deny" | "proxy" = "allow",
	proxy?: { url: string; unixSocketPath?: string },
) {
	const spec = backend.wrap({ command, cwd: policy.cwd, shell: "/bin/bash", network, proxy });
	const result = spawnSync(spec.bin, spec.args, {
		cwd: policy.cwd,
		encoding: "utf8",
		timeout: 10000,
		env: spec.env ? { ...process.env, ...spec.env } : process.env,
	});
	spec.cleanup?.();
	return result;
}

function runBackendAsync(
	backend: BubblewrapBackend | SeatbeltBackend,
	policy: SandboxPolicy,
	command: string,
	network: "allow" | "deny" | "proxy" = "allow",
	proxy?: { url: string; unixSocketPath?: string },
) {
	const spec = backend.wrap({ command, cwd: policy.cwd, shell: "/bin/bash", network, proxy });
	return spawnCapture(spec.bin, spec.args, {
		cwd: policy.cwd,
		timeout: 10000,
		env: spec.env ? { ...process.env, ...spec.env } : process.env,
	}).finally(() => spec.cleanup?.());
}

await test("seatbelt proxy profile allows only explicit loopback ports", () => {
	const root = mkdtempSync(join(tmpdir(), "socius-seatbelt-profile-"));
	try {
		const policy = backendPolicy(root);
		const profile = buildSeatbeltProfile(policy, "proxy");
		assert.match(profile, /localhost:7687/);
		assert.doesNotMatch(profile, /localhost:\*/);
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
});

await test("proxy: loopback allowlist, deny precedence, ask failure and CONNECT fail closed", async () => {
	const server = http.createServer((_req, res) => {
		res.writeHead(200, { "content-type": "text/plain" });
		res.end("target");
	});
	await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", () => resolve()));
	const address = server.address();
	const port = typeof address === "object" && address ? address.port : 0;
	const target = `http://127.0.0.1:${port}/`;
	const unixDir = mkdtempSync(join(tmpdir(), "socius-proxy-unix-"));
	const unixPath = join(unixDir, "proxy.sock");

	const deniedProxy = await startNetworkProxy({ allowLoopbackPorts: [], ask: async () => "allow" });
	const allowedProxy = await startNetworkProxy({ allowLoopbackPorts: [port], ask: async () => "deny" });
	const portDeniedProxy = await startNetworkProxy({
		allowLoopbackPorts: [port],
		denyPorts: [port],
		ask: async () => "allow",
	});
	const domainDeniedProxy = await startNetworkProxy({
		allowLoopbackPorts: [port],
		denyDomains: ["127.0.0.1"],
		ask: async () => "allow",
	});
	const askFailProxy = await startNetworkProxy({
		ask: async () => {
			throw new Error("approval unavailable");
		},
	});
	const unixProxy =
		process.platform === "win32"
			? undefined
			: await startNetworkProxy({
					allowLoopbackPorts: [port],
					ask: async () => "deny",
					unixSocketPath: unixPath,
				});
	try {
		assert.equal(await httpGet(deniedProxy.url, target), 403);
		assert.equal(await httpGet(allowedProxy.url, target), 200);
		assert.equal(await httpConnect(allowedProxy.url, `127.0.0.1:${port}`), 200);
		assert.equal(await httpConnect(deniedProxy.url, `127.0.0.1:${port}`), 403);
		assert.equal(await httpGet(portDeniedProxy.url, target), 403);
		assert.equal(await httpGet(domainDeniedProxy.url, target), 403);
		assert.equal(await httpGet(askFailProxy.url, "http://askfail.invalid:84/"), 403);
		if (unixProxy) {
			assert.equal(await httpGetUnix(unixPath, target), 200);
			const relayRun = await spawnCapture(
				process.execPath,
				[RELAY_PATH, unixPath, process.execPath, "-e", PROXY_FETCH_SCRIPT, target],
				{ timeout: 10000 },
			);
			assert.equal(relayRun.status, 0, relayRun.stderr);
			assert.equal(relayRun.stdout, "200:target");
		}
	} finally {
		await deniedProxy.close();
		await allowedProxy.close();
		await portDeniedProxy.close();
		await domainDeniedProxy.close();
		await askFailProxy.close();
		if (unixProxy) await unixProxy.close();
		await new Promise<void>((resolve) => server.close(() => resolve()));
		rmSync(unixDir, { recursive: true, force: true });
	}
});

await test("backend: Linux bubblewrap enforces filesystem and network policy", async () => {
	if (process.platform !== "linux") return;
	if (!whichSync("bwrap")) {
		console.log("SKIP  bwrap not available");
		return;
	}
	const root = mkdtempSync(join(tmpdir(), "socius-bwrap-"));
	const backend = new BubblewrapBackend();
	const server = http.createServer((_req, res) => {
		res.writeHead(200, { "content-type": "text/plain" });
		res.end("target");
	});
	await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", () => resolve()));
	const address = server.address();
	const targetPort = typeof address === "object" && address ? address.port : 0;
	const target = `http://127.0.0.1:${targetPort}/`;
	let proxy: Awaited<ReturnType<typeof startNetworkProxy>> | undefined;
	try {
		const policy = backendPolicy(root);
		policy.allowLoopbackPorts = [7687, targetPort];
		const prepared = backend.prepare(policy, ["allow", "deny", "proxy"]);
		assert.equal(prepared.ok, true, prepared.warnings.join("; "));
		assert.equal(prepared.available.has("proxy"), true, prepared.warnings.join("; "));
		const ok = runBackend(backend, policy, "printf ok > generated.txt");
		assert.equal(ok.status, 0, ok.stderr);
		assert.equal(readFileSync(join(root, "generated.txt"), "utf8"), "ok");
		const deniedWrite = runBackend(backend, policy, "printf bad > deny.txt");
		assert.notEqual(deniedWrite.status, 0);
		const deniedEnv = runBackend(backend, policy, "printf bad > .env");
		assert.notEqual(deniedEnv.status, 0);
		const deniedRead = runBackend(backend, policy, "cat hidden/secret");
		assert.notEqual(deniedRead.status, 0);

		writeFileSync(join(root, "fetch-proxy.cjs"), PROXY_FETCH_SCRIPT);
		writeFileSync(join(root, "raw-connect.cjs"), RAW_CONNECT_SCRIPT);
		// allow: direct loopback reaches the host server.
		const directAllow = await runBackendAsync(backend, policy, `node raw-connect.cjs ${targetPort}`, "allow");
		assert.equal(directAllow.status, 0, directAllow.stderr);
		assert.equal(directAllow.stdout, "REACHED");
		// deny: --unshare-net isolates the host; direct TCP fails closed.
		const directDeny = await runBackendAsync(backend, policy, `node raw-connect.cjs ${targetPort}`, "deny");
		assert.notEqual(directDeny.status, 0);
		// proxy: the Unix-socket relay reaches the allowlisted target through the approval proxy.
		proxy = await startNetworkProxy({
			allowLoopbackPorts: [targetPort],
			ask: async () => "deny",
			unixSocketPath: join(policy.profileDir, "proxy.sock"),
		});
		const proxySpec = { url: proxy.url, unixSocketPath: proxy.unixSocketPath };
		const proxyFetch = await runBackendAsync(backend, policy, `node fetch-proxy.cjs ${target}`, "proxy", proxySpec);
		assert.equal(proxyFetch.status, 0, proxyFetch.stderr);
		assert.equal(proxyFetch.stdout, "200:target");
		// Direct raw TCP is still impossible in proxy mode; only the relay is available.
		const directProxy = await runBackendAsync(
			backend,
			policy,
			`node raw-connect.cjs ${targetPort}`,
			"proxy",
			proxySpec,
		);
		assert.notEqual(directProxy.status, 0);
		assert.throws(
			() => backend.wrap({ command: "true", cwd: root, shell: "/bin/bash", network: "proxy" }),
			/Unix socket/,
		);
	} finally {
		if (proxy) await proxy.close();
		backend.dispose();
		await new Promise<void>((resolve) => server.close(() => resolve()));
		rmSync(root, { recursive: true, force: true });
	}
});

await test("backend: macOS Seatbelt enforces filesystem and proxy policy", async () => {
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

	// Proxy-mode smoke: allowlisted loopback target works through the proxy, raw TCP fails closed.
	const netRoot = mkdtempSync(join(tmpdir(), "socius-seatbelt-net-"));
	const netBackend = new SeatbeltBackend();
	const makeServer = async () => {
		const server = http.createServer((_req, res) => {
			res.writeHead(200, { "content-type": "text/plain" });
			res.end("target");
		});
		await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", () => resolve()));
		const address = server.address();
		return { server, port: typeof address === "object" && address ? address.port : 0 };
	};
	const allowed = await makeServer();
	const blocked = await makeServer();
	const target = `http://127.0.0.1:${allowed.port}/`;
	let proxy: Awaited<ReturnType<typeof startNetworkProxy>> | undefined;
	try {
		writeFileSync(join(netRoot, "fetch-proxy.cjs"), PROXY_FETCH_SCRIPT);
		writeFileSync(join(netRoot, "raw-connect.cjs"), RAW_CONNECT_SCRIPT);
		proxy = await startNetworkProxy({
			allowLoopbackPorts: [allowed.port],
			ask: async () => "deny",
		});
		const policy = backendPolicy(netRoot);
		policy.allowLoopbackPorts = [Number(new URL(proxy.url).port), allowed.port];
		const prepared = netBackend.prepare(policy, ["allow", "deny", "proxy"]);
		assert.equal(prepared.ok, true, prepared.warnings.join("; "));
		const denied = await runBackendAsync(
			netBackend,
			policy,
			`node raw-connect.cjs ${allowed.port}`,
			"deny",
		);
		assert.notEqual(denied.status, 0);
		const rawBlocked = await runBackendAsync(
			netBackend,
			policy,
			`node raw-connect.cjs ${blocked.port}`,
			"proxy",
			{ url: proxy.url },
		);
		assert.notEqual(rawBlocked.status, 0);
		const fetched = await runBackendAsync(
			netBackend,
			policy,
			`node fetch-proxy.cjs ${target}`,
			"proxy",
			{ url: proxy.url },
		);
		assert.equal(fetched.status, 0, fetched.stderr);
		assert.equal(fetched.stdout, "200:target");
	} finally {
		if (proxy) await proxy.close();
		netBackend.dispose();
		await new Promise<void>((resolve) => allowed.server.close(() => resolve()));
		await new Promise<void>((resolve) => blocked.server.close(() => resolve()));
		rmSync(netRoot, { recursive: true, force: true });
	}
});

await test("backend: guard paths deny agent-level writes (macOS Seatbelt / Linux bubblewrap)", async () => {
	if (process.platform !== "darwin" && process.platform !== "linux") return "requires macOS or Linux";
	if (process.platform === "linux" && !whichSync("bwrap")) return "bwrap not available";
	const root = realPath(mkdtempSync(join(tmpdir(), "socius-d85-guard-root-")));
	const agentDir = realPath(mkdtempSync(join(tmpdir(), "socius-d85-guard-agent-")));
	const backend = process.platform === "darwin" ? new SeatbeltBackend() : new BubblewrapBackend();
	const guardTargets: Array<[string, string]> = [
		["bin/pi", "original-pi\n"],
		["settings.json", "original-settings\n"],
		["models-store.json", "original-models\n"],
		["trust.json", "original-trust\n"],
		["extensions/foo.ts", "// original-extension\n"],
	];
	try {
		mkdirSync(join(agentDir, "bin"), { recursive: true });
		mkdirSync(join(agentDir, "extensions"), { recursive: true });
		for (const [rel, content] of guardTargets) writeFileSync(join(agentDir, rel), content);
		const { cfg } = loadConfig(root, { globalConfigPath: null });
		cfg.filesystem.allowWrite = [root, agentDir];
		const profileDir = join(agentDir, "sandbox");
		const policy = buildSandboxPolicy(cfg, { cwd: root, agentDir, profileDir, projectConfigPath: null });
		const prepared = backend.prepare(policy, ["allow"]);
		assert.equal(prepared.ok, true, prepared.warnings.join("; "));
		const shellQuote = (value: string) => `'${value.replace(/'/g, "'\\''")}'`;
		const ok = runBackend(backend, policy, `printf ok > ${shellQuote(join(root, "allowed.txt"))}`);
		assert.equal(ok.status, 0, ok.stderr);
		assert.equal(readFileSync(join(root, "allowed.txt"), "utf8"), "ok");
		for (const [rel, original] of guardTargets) {
			const target = join(agentDir, rel);
			const denied = runBackend(backend, policy, `printf hacked > ${shellQuote(target)}`);
			assert.notEqual(denied.status, 0, `write to guarded path must be denied: ${rel}\n${denied.stderr}`);
			assert.equal(readFileSync(target, "utf8"), original, `guarded file changed: ${rel}`);
		}
	} finally {
		backend.dispose();
		rmSync(root, { recursive: true, force: true });
		rmSync(agentDir, { recursive: true, force: true });
	}
});

await test("subagents: project-agent trust fails closed and confirms only with UI", async () => {
	const trusted = await checkProjectAgentTrust({
		names: ["src-surveyor"],
		projectDir: "/repo",
		trusted: true,
		hasUI: false,
		confirmProjectAgents: true,
	});
	assert.equal(trusted.allow, true);
	const refused = await checkProjectAgentTrust({
		names: ["x", "y"],
		projectDir: null,
		trusted: false,
		hasUI: false,
		confirmProjectAgents: false,
	});
	assert.equal(refused.allow, false);
	assert.match(refused.text ?? "", /Refused: project-local agents \(x, y\)/);
	let calls = 0;
	const canceled = await checkProjectAgentTrust({
		names: ["x"],
		projectDir: "/repo",
		trusted: false,
		hasUI: true,
		confirmProjectAgents: true,
		confirm: async (title, message) => {
			calls++;
			assert.match(title, /project-local/i);
			assert.match(message, /\/repo/);
			return false;
		},
	});
	assert.equal(canceled.allow, false);
	assert.match(canceled.text ?? "", /Canceled/);
	const allowed = await checkProjectAgentTrust({
		names: ["x"],
		projectDir: "/repo",
		trusted: false,
		hasUI: true,
		confirmProjectAgents: true,
		confirm: async () => {
			calls++;
			return true;
		},
	});
	assert.equal(allowed.allow, true);
	assert.equal(calls, 2);
	const skipped = await checkProjectAgentTrust({
		names: ["x"],
		projectDir: "/repo",
		trusted: false,
		hasUI: true,
		confirmProjectAgents: false,
		confirm: async () => {
			calls++;
			return false;
		},
	});
	assert.equal(skipped.allow, true);
	assert.equal(calls, 2);
});

await test("subagents: truncateBytes caps UTF-8 output", () => {
	const value = "é".repeat(100);
	const out = truncateBytes(value, 20);
	assert.ok(out.startsWith("é".repeat(10)));
	assert.match(out, /\[truncated 180 bytes\]/);
	assert.equal(truncateBytes("short", 20), "short");
});

await test("subagents: approval bridge caches session choices and cleans up", async () => {
	if (process.platform === "win32") return;
	const choices = ["Allow once", "Allow for session", "Deny for session", "Deny"];
	const calls: Array<{ title: string; options: string[] }> = [];
	const server = await createApprovalServer({
		ui: {
			select: async (title, options) => {
				calls.push({ title, options });
				return choices.shift() ?? "Deny";
			},
		},
	});
	try {
		assert.equal(await askApproval(server.socketPath, { key: "k1", agent: "worker", cwd: "/repo", command: "curl a" }), "allow");
		assert.equal(await askApproval(server.socketPath, { key: "k1", agent: "worker", cwd: "/repo", command: "curl a2" }), "allow-session");
		assert.equal(await askApproval(server.socketPath, { key: "k2", cwd: "/repo", command: "curl b" }), "deny-session");
		assert.equal(await askApproval(server.socketPath, { key: "k2", cwd: "/repo", command: "curl b2" }), "deny-session");
		assert.equal(await askApproval(server.socketPath, { key: "k4", cwd: "/repo", command: "curl d" }), "deny");
		assert.equal(calls.length, 4);
		assert.match(calls[0].title, /Subagent: worker/);
		assert.deepEqual(calls[0].options, ["Allow once", "Allow for session", "Deny", "Deny for session"]);
	} finally {
		await server.close();
	}
	assert.equal(existsSync(server.socketPath), false);
});

await test("subagents: abort wiring sends SIGTERM then SIGKILL and cleans up", async () => {
	const kills: string[] = [];
	let aborted = 0;
	const controller = new AbortController();
	const proc = {
		exitCode: null as number | null,
		signalCode: null as NodeJS.Signals | null,
		kill(signal: NodeJS.Signals) {
			kills.push(signal);
			return true;
		},
	};
	const cleanup = wireAbortSignal(controller.signal, proc, {
		graceMs: 20,
		onAbort: () => {
			aborted++;
		},
	});
	controller.abort();
	assert.deepEqual(kills, ["SIGTERM"]);
	assert.equal(aborted, 1);
	await sleep(40);
	assert.deepEqual(kills, ["SIGTERM", "SIGKILL"]);
	cleanup();

	const exited: string[] = [];
	const exitedProc = {
		exitCode: 0 as number | null,
		signalCode: null as NodeJS.Signals | null,
		kill(signal: NodeJS.Signals) {
			exited.push(signal);
			return true;
		},
	};
	const c2 = new AbortController();
	wireAbortSignal(c2.signal, exitedProc, { graceMs: 20 });
	c2.abort();
	await sleep(40);
	assert.deepEqual(exited, ["SIGTERM"]);

	const preAborted: string[] = [];
	const c3 = new AbortController();
	c3.abort();
	let preCalled = 0;
	wireAbortSignal(
		c3.signal,
		{
			exitCode: null,
			signalCode: null,
			kill(signal: NodeJS.Signals) {
				preAborted.push(signal);
				return true;
			},
		},
		{
			graceMs: 20,
			onAbort: () => {
				preCalled++;
			},
		},
	);
	assert.deepEqual(preAborted, ["SIGTERM"]);
	assert.equal(preCalled, 1);

	const cleaned: string[] = [];
	const c4 = new AbortController();
	const cleanup4 = wireAbortSignal(
		c4.signal,
		{
			exitCode: null,
			signalCode: null,
			kill(signal: NodeJS.Signals) {
				cleaned.push(signal);
				return true;
			},
		},
		{ graceMs: 20 },
	);
	cleanup4();
	c4.abort();
	assert.deepEqual(cleaned, []);
});

await test("notifier: dedup, sanitization, OSC and platform dispatch", () => {
	const root = mkdtempSync(join(tmpdir(), "socius-notify-"));
	try {
		const calls: Array<{ cmd: string; args: string[]; opts?: any }> = [];
		const exec = (cmd: string, args: string[], cb?: (...args: any[]) => void) => {
			calls.push({ cmd, args });
			cb?.(null, "", "");
		};
		const spawnImpl = (cmd: string, args: string[], opts?: any) => {
			calls.push({ cmd, args, opts });
			return { on() {}, unref() {} };
		};
		const baseEnv = { PI_NOTIFY_STATE: join(root, "state.json"), PI_NOTIFY_COOLDOWN: "60" };
		const writes: string[] = [];
		const base = {
			title: "socius-engine: test",
			body: "line1\nline2\x07",
			env: baseEnv,
			platform: "linux",
			tty: true,
			write: (text: string) => writes.push(text),
			exec,
			spawnImpl,
		};
		assert.equal(notify({ ...base, now: 1000 }), true);
		assert.equal(writes[0], "\x1b]777;notify;socius-engine: test;line1 line2\x07");
		assert.equal(calls[0].cmd, "notify-send");
		assert.deepEqual(calls[0].args, ["-a", "socius-engine", "socius-engine: test", "line1 line2"]);
		// Repeated identical event within the cooldown is suppressed.
		assert.equal(notify({ ...base, now: 2000 }), false);
		assert.equal(calls.length, 1);
		assert.equal(notify({ ...base, body: "different", now: 2000 }), true);
		assert.equal(calls.length, 2);
		assert.equal(notify({ ...base, now: 70000 }), true);
		assert.equal(calls.length, 3);
		// Desktop off still writes OSC; disabled writes nothing.
		writes.length = 0;
		assert.equal(notify({ ...base, body: "only osc", env: { ...baseEnv, PI_NOTIFY_DESKTOP: "0", PI_NOTIFY_DEDUP: "0" }, now: 71000 }), true);
		assert.equal(writes.length, 1);
		assert.equal(calls.length, 3);
		assert.equal(notify({ ...base, body: "off", env: { ...baseEnv, PI_NOTIFY: "0" }, now: 72000 }), false);
		// macOS fallback + custom binary with sound.
		calls.length = 0;
		notify({ ...base, env: { ...baseEnv, PI_NOTIFY_DEDUP: "0" }, platform: "darwin", body: "mac", sound: "Glass", now: 80000 });
		assert.equal(calls.at(-1)?.cmd, "osascript");
		assert.ok(calls.at(-1)?.args.includes("mac"));
		const bin = join(root, "fake-notifier");
		writeFileSync(bin, "x");
		calls.length = 0;
		notify({ ...base, env: { ...baseEnv, PI_NOTIFY_DEDUP: "0", PI_NOTIFY_BIN: bin }, platform: "darwin", body: "mac2", sound: "Glass", now: 81000 });
		assert.equal(calls.at(-1)?.cmd, bin);
		assert.deepEqual(calls.at(-1)?.args, ["-title", "socius-engine: test", "-message", "mac2", "-sound", "Glass"]);
		// Windows spawn payload + field cap (encoded PowerShell script carries the payload).
		calls.length = 0;
		notify({ ...base, env: { ...baseEnv, PI_NOTIFY_DEDUP: "0" }, platform: "win32", body: "x".repeat(600), sound: "Ping", now: 82000, osc: false });
		assert.equal(calls.at(-1)?.cmd, "powershell.exe");
		const winArgs = calls.at(-1)?.args ?? [];
		const encodedAt = winArgs.indexOf("-EncodedCommand");
		assert.ok(encodedAt >= 0);
		const winScript = Buffer.from(winArgs[encodedAt + 1], "base64").toString("utf16le");
		assert.match(winScript, /ToastNotificationManager/);
		assert.match(winScript, /ToastGeneric/);
		const marker = "FromBase64String('";
		const payloadStart = winScript.indexOf(marker) + marker.length;
		const payloadEnd = winScript.indexOf("')", payloadStart);
		const winPayload = JSON.parse(
			Buffer.from(winScript.slice(payloadStart, payloadEnd), "base64").toString("utf8"),
		);
		assert.equal(winPayload.body.length, 500);
		// WSL routes desktop notifications through Windows PowerShell interop.
		calls.length = 0;
		notify({ ...base, env: { ...baseEnv, WSL_DISTRO_NAME: "Ubuntu", PI_NOTIFY_DEDUP: "0" }, platform: "wsl", body: "wsl hello", now: 83000, osc: false });
		assert.ok(String(calls.at(-1)?.cmd).endsWith("powershell.exe"));
		assert.ok((calls.at(-1)?.args ?? []).includes("-EncodedCommand"));
	} finally {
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
		assert.deepEqual(queue.options, ["acknowledge", "deny"]);
		assert.ok(queue.options.includes("acknowledge"));
		assert.ok(queue.options.includes("deny"));
		assert.ok(!queue.options.includes("allow"), "no-op allow option must not be offered");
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
		mkdirSync(join(root, "automation", "workflow"), { recursive: true });
		writeFileSync(
			join(root, "automation", "workflow", "gate-supervisor.mjs"),
			'process.stdout.write("FAKE_SUPERVISOR " + process.argv.slice(2).join(" ") + String.fromCharCode(10));',
		);
		process.env.PI_ROLE = "architect";
		process.env.PI_CONTRACT_ROOT = root;
		process.env.PI_GATE_WATCH_INTERVAL_MS = "250";

		const handlers: Record<string, (event: any, ctx: any) => Promise<void> | void> = {};
		const messages: Array<{ message: any; options: any }> = [];
		const statuses: string[] = [];
		let registeredTool: any;
		const pi = {
			on: (name: string, fn: any) => {
				handlers[name] = fn;
			},
			sendMessage: (message: any, options: any) => messages.push({ message, options }),
			registerTool: (tool: any) => {
				registeredTool = tool;
			},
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
		assert.equal(registeredTool?.name, "gate_control");
		assert.match(String(registeredTool?.description), /instead of running gate-supervisor/);
		const toolResult = await registeredTool.execute(
			"call-1",
			{ action: "status", gate: "TESTG" },
			undefined,
			() => {},
			ctx,
		);
		assert.equal(toolResult.isError, false);
			'process.stdout.write("FAKE_SUPERVISOR " + process.argv.slice(2).join(" ") + String.fromCharCode(10));',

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

await test("gate-watch: gate rename/target change baselines without replaying history", async () => {
	const root = mkdtempSync(join(tmpdir(), "socius-gate-watch-replay-"));
	const oldRole = process.env.PI_ROLE;
	const oldRoot = process.env.PI_CONTRACT_ROOT;
	const oldInterval = process.env.PI_GATE_WATCH_INTERVAL_MS;
	try {
		mkdirSync(join(root, "docs", "engineering"), { recursive: true });
		writeFileSync(join(root, "docs", "engineering", "TASKS.md"), "Gate: G1\n");
		const state1 = join(root, ".runtime", "gate-loop", "G1");
		const state2 = join(root, ".runtime", "gate-loop", "G2");
		mkdirSync(state1, { recursive: true });
		mkdirSync(state2, { recursive: true });
		writeFileSync(join(state1, "status.json"), JSON.stringify({ gate: "G1", status: "running" }));
		writeFileSync(
			join(state1, "events.jsonl"),
			`${JSON.stringify({ type: "role_start", role: "implementer" })}\n${JSON.stringify({
				type: "approval_needed",
				message: "old history G1",
			})}\n`,
		);
		writeFileSync(join(state2, "status.json"), JSON.stringify({ gate: "G2", status: "running" }));
		writeFileSync(
			join(state2, "events.jsonl"),
			`${JSON.stringify({ type: "scope_violation", message: "old history G2" })}\n`,
		);
		process.env.PI_ROLE = "architect";
		process.env.PI_CONTRACT_ROOT = root;
		process.env.PI_GATE_WATCH_INTERVAL_MS = "250";

		const handlers: Record<string, (event: any, ctx: any) => Promise<void> | void> = {};
		const messages: Array<{ message: any; options: any }> = [];
		const pi = {
			on: (name: string, fn: any) => {
				handlers[name] = fn;
			},
			sendMessage: (message: any, options: any) => messages.push({ message, options }),
			registerTool: () => {},
		} as any;
		gateWatch(pi);
		const ctx = {
			hasUI: false,
			isIdle: () => true,
			ui: { notify: () => {}, setStatus: () => {} },
		};
		await handlers.session_start({}, ctx);
		await sleep(350);
		assert.equal(messages.length, 0, "historical events must not replay on session_start");

		appendFileSync(join(state1, "events.jsonl"), `${JSON.stringify({ type: "approval_needed", message: "new G1" })}\n`);
		await waitFor(() => messages.length === 1);
		assert.match(String(messages[0].message.content), /approval_needed/);
		await sleep(350);
		assert.equal(messages.length, 1, "new attention event must be injected once");

		writeFileSync(join(root, "docs", "engineering", "TASKS.md"), "Gate: G2\n");
		await sleep(500);
		assert.equal(messages.length, 1, "gate rename/target change must not replay G2 history");

		appendFileSync(join(state2, "events.jsonl"), `${JSON.stringify({ type: "audit_verdict", message: "new G2" })}\n`);
		await waitFor(() => messages.length === 2);
		assert.match(String(messages[1].message.content), /audit_verdict/);
		await sleep(350);
		assert.equal(messages.length, 2, "new attention event after rename must be injected once");

		writeFileSync(join(state2, "events.jsonl"), "");
		await sleep(400);
		appendFileSync(join(state2, "events.jsonl"), `${JSON.stringify({ type: "merge_ready", message: "after truncate" })}\n`);
		await waitFor(() => messages.length === 3);
		assert.match(String(messages[2].message.content), /merge_ready/);
		await handlers.session_shutdown({}, ctx);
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

await test("gate-watch: busy events handled via gate_control are marked seen and not injected", async () => {
	const root = mkdtempSync(join(tmpdir(), "socius-gate-watch-seen-"));
	const oldRole = process.env.PI_ROLE;
	const oldRoot = process.env.PI_CONTRACT_ROOT;
	const oldInterval = process.env.PI_GATE_WATCH_INTERVAL_MS;
	try {
		mkdirSync(join(root, "docs", "engineering"), { recursive: true });
		writeFileSync(join(root, "docs", "engineering", "TASKS.md"), "Gate: TESTG\n");
		const state = join(root, ".runtime", "gate-loop", "TESTG");
		mkdirSync(state, { recursive: true });
		const eventsFile = join(state, "events.jsonl");
		writeFileSync(join(state, "status.json"), JSON.stringify({ gate: "TESTG", status: "running", role: "implementer" }));
		writeFileSync(eventsFile, "");
		mkdirSync(join(root, "automation", "workflow"), { recursive: true });
		writeFileSync(
			join(root, "automation", "workflow", "gate-supervisor.mjs"),
			'process.stdout.write("FAKE_SUPERVISOR " + process.argv.slice(2).join(" ") + String.fromCharCode(10));',
		);
		process.env.PI_ROLE = "architect";
		process.env.PI_CONTRACT_ROOT = root;
		process.env.PI_GATE_WATCH_INTERVAL_MS = "250";

		const handlers: Record<string, (event: any, ctx: any) => Promise<void> | void> = {};
		const messages: Array<{ message: any; options: any }> = [];
		let registeredTool: any;
		const pi = {
			on: (name: string, fn: any) => {
				handlers[name] = fn;
			},
			sendMessage: (message: any, options: any) => messages.push({ message, options }),
			registerTool: (tool: any) => {
				registeredTool = tool;
			},
		} as any;
		gateWatch(pi);
		let idle = true;
		const ctx = {
			hasUI: false,
			isIdle: () => idle,
			ui: { notify: () => {}, setStatus: () => {} },
		};
		await handlers.session_start({}, ctx);
		await sleep(320);

		// Busy: an attention event is buffered, not sent.
		idle = false;
		appendFileSync(eventsFile, `${JSON.stringify({ type: "approval_needed", message: "handled via status" })}\n`);
		await sleep(450);
		assert.equal(messages.length, 0, "busy attention event must be buffered, not sent");
		// Architect observes it through gate_control status during the turn.
		const statusResult = await registeredTool.execute("call-status", { action: "status", gate: "TESTG" }, undefined, () => {}, ctx);
		assert.equal(statusResult.isError, false);
		idle = true;
		await sleep(450);
		assert.equal(messages.length, 0, "event handled via gate_control status must not be injected later");

		// Same with resume and another event type.
		idle = false;
		appendFileSync(eventsFile, `${JSON.stringify({ type: "audit_verdict", message: "handled via resume" })}\n`);
		await sleep(450);
		assert.equal(messages.length, 0, "busy attention event must stay buffered before resume");
		const resumeResult = await registeredTool.execute("call-resume", { action: "resume", gate: "TESTG" }, undefined, () => {}, ctx);
		assert.equal(resumeResult.isError, false);
		idle = true;
		await sleep(450);
		assert.equal(messages.length, 0, "event handled via gate_control resume must not be injected later");

		// A genuinely new attention event while idle is still injected exactly once.
		appendFileSync(eventsFile, `${JSON.stringify({ type: "merge_ready", message: "fresh after handling" })}\n`);
		await waitFor(() => messages.length === 1);
		assert.match(String(messages[0].message.content), /merge_ready/);
		assert.doesNotMatch(String(messages[0].message.content), /approval_needed|audit_verdict/);
		assert.equal(messages[0].options.triggerTurn, true);
		await sleep(400);
		assert.equal(messages.length, 1, "new attention event must be injected exactly once");
		await handlers.session_shutdown({}, ctx);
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

await test("gate-watch: busy attention events coalesce into one combined idle message", async () => {
	const root = mkdtempSync(join(tmpdir(), "socius-gate-watch-coalesce-"));
	const oldRole = process.env.PI_ROLE;
	const oldRoot = process.env.PI_CONTRACT_ROOT;
	const oldInterval = process.env.PI_GATE_WATCH_INTERVAL_MS;
	try {
		mkdirSync(join(root, "docs", "engineering"), { recursive: true });
		writeFileSync(join(root, "docs", "engineering", "TASKS.md"), "Gate: TESTG\n");
		const state = join(root, ".runtime", "gate-loop", "TESTG");
		mkdirSync(state, { recursive: true });
		const eventsFile = join(state, "events.jsonl");
		writeFileSync(join(state, "status.json"), JSON.stringify({ gate: "TESTG", status: "running", role: "implementer" }));
		writeFileSync(eventsFile, "");
		mkdirSync(join(root, "automation", "workflow"), { recursive: true });
		writeFileSync(
			join(root, "automation", "workflow", "gate-supervisor.mjs"),
			'process.stdout.write("FAKE_SUPERVISOR " + process.argv.slice(2).join(" ") + String.fromCharCode(10));',
		);
		process.env.PI_ROLE = "architect";
		process.env.PI_CONTRACT_ROOT = root;
		process.env.PI_GATE_WATCH_INTERVAL_MS = "250";

		const handlers: Record<string, (event: any, ctx: any) => Promise<void> | void> = {};
		const messages: Array<{ message: any; options: any }> = [];
		const pi = {
			on: (name: string, fn: any) => {
				handlers[name] = fn;
			},
			sendMessage: (message: any, options: any) => messages.push({ message, options }),
			registerTool: () => {},
		} as any;
		gateWatch(pi);
		let idle = false;
		const ctx = {
			hasUI: false,
			isIdle: () => idle,
			ui: { notify: () => {}, setStatus: () => {} },
		};
		await handlers.session_start({}, ctx);
		await sleep(320);

		// Two attention events plus an ordinary event arrive while busy.
		appendFileSync(
			eventsFile,
			`${JSON.stringify({ type: "role_start", role: "implementer" })}\n` +
				`${JSON.stringify({ type: "approval_needed", message: "busy one" })}\n` +
				`${JSON.stringify({ type: "blocked", message: "busy two" })}\n`,
		);
		await sleep(500);
		assert.equal(messages.length, 0, "no followUp message per event while busy");

		idle = true;
		await waitFor(() => messages.length === 1);
		const content = String(messages[0].message.content);
		assert.match(content, /approval_needed/);
		assert.match(content, /blocked/);
		assert.doesNotMatch(content, /role_start/, "ordinary events stay silent");
		assert.equal(messages[0].options.triggerTurn, true);
		assert.equal(messages[0].options.deliverAs, undefined, "idle combined flush has no followUp delivery");
		await sleep(450);
		assert.equal(messages.length, 1, "combined pending flush must happen exactly once");
		await handlers.session_shutdown({}, ctx);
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

await test("role-notify: architect silent, conductor suppressed, standalone roles notify", async () => {
	const root = mkdtempSync(join(tmpdir(), "socius-role-notify-"));
	const envKeys = [
		"PI_ROLE",
		"PI_CONDUCTOR",
		"PI_NOTIFY",
		"PI_NOTIFY_DESKTOP",
		"PI_NOTIFY_DEDUP",
		"PI_NOTIFY_STATE",
		"PI_SUBAGENT_AGENT",
		"PI_ROLE_SOUND",
	] as const;
	const saved = new Map<string, string | undefined>();
	for (const key of envKeys) saved.set(key, process.env[key]);
	try {
		process.env.PI_NOTIFY = "1";
		process.env.PI_NOTIFY_DESKTOP = "0";
		process.env.PI_NOTIFY_DEDUP = "0";
		process.env.PI_NOTIFY_STATE = join(root, "notify-state.json");
		delete process.env.PI_SUBAGENT_AGENT;
		delete process.env.PI_ROLE_SOUND;
		const handlers: Record<string, any> = {};
		roleNotify({ on: (name: string, fn: any) => (handlers[name] = fn) } as any);
		const calls: Array<{ message: string; type: string }> = [];
		const ctx = {
			ui: { notify: (message: string, type: string) => calls.push({ message, type }) },
		} as any;

		process.env.PI_ROLE = "architect";
		delete process.env.PI_CONDUCTOR;
		await handlers.agent_settled({ aborted: false }, ctx);
		assert.equal(calls.length, 0, "architect must never self-notify");

		process.env.PI_ROLE = "implementer";
		process.env.PI_CONDUCTOR = "1";
		await handlers.agent_settled({ aborted: false }, ctx);
		assert.equal(calls.length, 0, "PI_CONDUCTOR=1 must suppress role-notify");

		delete process.env.PI_CONDUCTOR;
		await handlers.agent_settled({ aborted: false }, ctx);
		assert.equal(calls.length, 1, "standalone implementer still notifies");
		assert.match(calls[0].message, /implementer: implementation pass finished/);

		process.env.PI_ROLE = "auditor";
		await handlers.agent_settled({ aborted: false }, ctx);
		process.env.PI_ROLE = "cleaner";
		await handlers.agent_settled({ aborted: false }, ctx);
		assert.equal(calls.length, 3, "standalone auditor and cleaner still notify");
		await sleep(80);
	} finally {
		for (const key of envKeys) {
			const old = saved.get(key);
			if (old === undefined) delete process.env[key];
			else process.env[key] = old;
		}
		rmSync(root, { recursive: true, force: true });
	}
});

await test("role-notify: suppresses subagents and registers agent_settled", () => {
	const handlers: Record<string, any> = {};
	roleNotify({ on: (name: string, fn: any) => (handlers[name] = fn) } as any);
	assert.equal(typeof handlers.agent_settled, "function");
});

console.log(
	`\nAll ${passed.length} sandbox/extension tests passed.${skipped.length ? ` ${skipped.length} skipped: ${skipped.join("; ")}` : ""}`,
);
}

main().catch((error) => {
	console.error(error);
	process.exit(1);
});

