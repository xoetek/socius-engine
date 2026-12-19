#!/usr/bin/env node
/**
 * Render a machine-local local-sandbox policy from the repo's .env.
 *
 * The provider allowlist is derived from LLM_BASE_URL / LLM_SYSTEM2_BASE_URL instead
 * of hardcoding a single provider host; loopback ports are the container/Neo4j set and
 * on macOS Docker Desktop's resolved Unix socket is allowlisted so no TCP relay is needed.
 * Output is a template for ~/.pi/agent/extensions/local-sandbox.json (never commit the
 * live policy).
 *
 * Usage:
 *   node automation/workflow/sandbox-config.mjs [--mode proxy|ask|deny|allow]
 *        [--allow-host extra.example.com] [--no-require-kernel]
 *        [--write [path]] [--force]
 */
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, isAbsolute, join, resolve } from "node:path";

function fail(message, code = 2) {
	process.stderr.write(`sandbox-config: ${message}\n`);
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

function parseEnvFile(file) {
	const out = {};
	if (!existsSync(file)) return out;
	for (const raw of readFileSync(file, "utf8").split(/\r?\n/)) {
		const line = raw.trim();
		if (!line || line.startsWith("#")) continue;
		const eq = line.indexOf("=");
		if (eq <= 0) continue;
		const key = line.slice(0, eq).trim();
		let value = line.slice(eq + 1).trim();
		if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(key)) continue;
		if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
			value = value.slice(1, -1);
		}
		out[key] = value;
	}
	return out;
}

function hostOf(url) {
	try {
		const parsed = new URL(url);
		const host = parsed.hostname.toLowerCase();
		if (!host || host === "localhost" || host === "127.0.0.1" || host === "::1") return null;
		return host;
	} catch {
		return null;
	}
}

function expandUnixSocketPath(value) {
	const trimmed = value.trim();
	if (!trimmed) return null;
	let p = trimmed;
	if (p === "~") p = homedir();
	else if (p.startsWith("~/") || p.startsWith("~\\")) p = join(homedir(), p.slice(2));
	if (!isAbsolute(p)) p = resolve(p);
	try {
		return realpathSync(p);
	} catch {
		return resolve(p);
	}
}

function resolveDockerSocket() {
	const envSocket = (process.env.DOCKER_SOCKET || "").trim();
	if (envSocket) {
		const stripped = envSocket.startsWith("unix://") ? envSocket.slice("unix://".length) : envSocket;
		const resolved = expandUnixSocketPath(stripped);
		if (resolved) return resolved;
	}
	try {
		const host = execFileSync(
			"docker",
			["context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
			{ encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] },
		).trim();
		if (host.startsWith("unix://")) {
			const resolved = expandUnixSocketPath(host.slice("unix://".length));
			if (resolved) return resolved;
		}
	} catch {
		// docker missing or context inspect failed: fall through to Docker Desktop's default.
	}
	return expandUnixSocketPath(join(homedir(), ".docker", "run", "docker.sock"));
}

function unixSockets() {
	const sockets = [];
	const add = (value) => {
		let trimmed = String(value ?? "").trim();
		if (!trimmed) return;
		if (trimmed.startsWith("unix://")) trimmed = trimmed.slice("unix://".length);
		if (!trimmed) return;
		const resolved = expandUnixSocketPath(trimmed);
		if (resolved && !sockets.includes(resolved)) sockets.push(resolved);
	};
	const envSockets = process.env.PI_SANDBOX_ALLOW_UNIX_SOCKETS;
	if (envSockets) {
		for (const item of envSockets.split(",")) {
			if (item.trim()) add(item);
		}
	}
	if (process.platform === "darwin") add(resolveDockerSocket());
	const dockerHost = (process.env.DOCKER_HOST || "").trim();
	if (dockerHost.startsWith("unix://")) add(dockerHost.slice("unix://".length));
	return sockets;
}

function parseArgs(argv) {
	const opts = { mode: "proxy", requireKernel: true, write: false, force: false, hosts: [] };
	for (let i = 0; i < argv.length; i++) {
		const arg = argv[i];
		if (arg === "--help" || arg === "-h") opts.help = true;
		else if (arg === "--force") opts.force = true;
		else if (arg === "--no-require-kernel") opts.requireKernel = false;
		else if (arg === "--write") {
			opts.write = true;
			if (argv[i + 1] && !argv[i + 1].startsWith("--")) opts.path = argv[++i];
		} else if (arg === "--mode") opts.mode = argv[++i] ?? "";
		else if (arg.startsWith("--mode=")) opts.mode = arg.slice("--mode=".length);
		else if (arg === "--allow-host") {
			const host = argv[++i];
			if (host) opts.hosts.push(host);
		} else if (arg.startsWith("--allow-host=")) opts.hosts.push(arg.slice("--allow-host=".length));
		else fail(`unknown option: ${arg}`);
	}
	return opts;
}

const opts = parseArgs(process.argv.slice(2));
if (opts.help) {
	process.stdout.write(readFileSync(new URL(import.meta.url), "utf8").split("*/")[0].replace(/^\/\*\*\n?/, ""));
	process.exit(0);
}
if (!["allow", "deny", "ask", "proxy"].includes(opts.mode)) fail(`invalid --mode: ${opts.mode}`);

const root = repoRoot();
const env = parseEnvFile(join(root, ".env"));
const hosts = new Set();
for (const key of ["LLM_BASE_URL", "LLM_SYSTEM2_BASE_URL"]) {
	const host = hostOf(env[key]);
	if (host) hosts.add(host);
}
for (const host of opts.hosts) if (host.trim()) hosts.add(host.trim().toLowerCase());

const config = {
	enabled: true,
	backend: "auto",
	requireKernelSandbox: opts.requireKernel,
	network: {
		mode: opts.mode,
		offline: false,
		denyPorts: [],
		denyDomains: [],
		allowDomains: [...hosts].sort(),
		allowLoopbackPorts: [7687, 7474, 7688],
		allowUnixSockets: unixSockets(),
	},
	filesystem: {
		denyRead: [
			"~/.ssh",
			"~/.aws",
			"~/.gnupg",
			"~/.config/gcloud",
			"~/.docker/config.json",
			"~/.pi/agent/auth.json",
			".env",
			"**/.env",
			"*.local.env",
			"**/*.local.env",
			".env.local",
			"**/.env.local",
		],
		allowWrite: [".", "/tmp", "~/.pi/agent"],
		denyWrite: [".env", ".env.*", "*.pem", "*.key", "~/.pi/agent/auth.json"],
		allowWriteAll: false,
	},
	envDeny: ["*_API_KEY", "*_TOKEN", "*_SECRET", "AWS_*", "GH_TOKEN", "GITHUB_TOKEN"],
	envAllow: ["LLM_API_KEY", "LLM_SYSTEM2_API_KEY"],
	notify: true,
};

const text = `${JSON.stringify(config, null, 2)}\n`;
if (!opts.write) {
	process.stdout.write(text);
	process.exit(0);
}

const target = opts.path
	? isAbsolute(opts.path)
		? opts.path
		: resolve(root, opts.path)
	: join(process.env.PI_AGENT_DIR || join(homedir(), ".pi", "agent"), "extensions", "local-sandbox.json");
if (existsSync(target) && !opts.force) {
	fail(`refusing to overwrite ${target}; pass --force or choose another path`, 1);
}
mkdirSync(dirname(target), { recursive: true });
writeFileSync(target, text, { encoding: "utf8", mode: 0o600 });
process.stdout.write(`sandbox-config: wrote ${target}\n`);
if (hosts.size === 0) {
	process.stderr.write(
		"sandbox-config: warning: no remote provider host found in .env; set LLM_BASE_URL or pass --allow-host\n",
	);
}
