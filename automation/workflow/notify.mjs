#!/usr/bin/env node
/**
 * Cross-platform, zero-dependency notifier for socius-engine.
 *
 * Used by:
 *   - .pi/extensions/role-notify.ts (role finished)
 *   - automation/workflow/gate-loop.sh / conductor events (approval needed, verdict, merge-ready)
 *
 * Best-effort by design: notification failures must never affect the session or loop.
 *
 * Environment:
 *   PI_NOTIFY=0           disable all notifications
 *   PI_NOTIFY_DESKTOP=0   disable only the desktop notification (keep OSC/TTY output)
 *   PI_NOTIFY_DEDUP=0     disable repeated-notification suppression
 *   PI_NOTIFY_COOLDOWN    dedup window in seconds (default 60; 0 disables)
 *   PI_NOTIFY_STATE       dedup state file (default <root>/.runtime/notify-state.json)
 *   PI_NOTIFY_BIN         macOS terminal-notifier/notifier binary override
 */

import { execFile, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_FIELD = 500;
const DEFAULT_COOLDOWN_SECONDS = 60;

function clean(value) {
	return String(value ?? "")
		.replace(/[\u0000-\u001f\u007f]/g, " ")
		.replace(/\s+/g, " ")
		.trim()
		.slice(0, MAX_FIELD);
}

function envValue(env, key) {
	return env ? env[key] : process.env[key];
}

function disabled(env) {
	const value = envValue(env, "PI_NOTIFY");
	return value === "0" || value === "false";
}

function desktopDisabled(env) {
	const value = envValue(env, "PI_NOTIFY_DESKTOP");
	return value === "0" || value === "false";
}

function cooldownMs(env) {
	const raw = envValue(env, "PI_NOTIFY_COOLDOWN");
	if (raw === undefined || raw === "") return DEFAULT_COOLDOWN_SECONDS * 1000;
	const seconds = Number(raw);
	if (!Number.isFinite(seconds) || seconds < 0) return DEFAULT_COOLDOWN_SECONDS * 1000;
	return seconds * 1000;
}

function stateFile(env) {
	const explicit = envValue(env, "PI_NOTIFY_STATE");
	if (explicit) return explicit;
	const root = envValue(env, "PI_CONTRACT_ROOT") || envValue(env, "PI_GATE_ROOT") || process.cwd();
	return join(root, ".runtime", "notify-state.json");
}

/** Returns true when this notification is new enough to deliver (and records it). */
function allowDelivery(env, title, body, now) {
	if (envValue(env, "PI_NOTIFY_DEDUP") === "0") return true;
	const windowMs = cooldownMs(env);
	if (windowMs <= 0) return true;
	const file = stateFile(env);
	let state = {};
	try {
		const parsed = JSON.parse(readFileSync(file, "utf8"));
		if (parsed && typeof parsed === "object") state = parsed;
	} catch {
		// missing or corrupt state is treated as empty
	}
	const key = createHash("sha256").update(`${title}\u0000${body}`).digest("hex");
	const last = Number(state[key] ?? 0);
	if (Number.isFinite(last) && last > 0 && now - last < windowMs) return false;
	const cutoff = now - 24 * 60 * 60 * 1000;
	const next = {};
	for (const [entryKey, timestamp] of Object.entries(state)) {
		if (Number(timestamp) >= cutoff) next[entryKey] = timestamp;
	}
	next[key] = now;
	try {
		mkdirSync(dirname(file), { recursive: true });
		writeFileSync(file, `${JSON.stringify(next)}\n`, "utf8");
	} catch {
		// Best effort: a read-only runtime dir must not block the notification.
	}
	return true;
}

function macNotifierPath(env) {
	const explicit = envValue(env, "PI_NOTIFY_BIN");
	if (explicit && existsSync(explicit)) return explicit;
	const app = join(homedir(), ".pi/agent/SociusNotifier.app/Contents/MacOS/terminal-notifier");
	if (existsSync(app)) return app;
	return null;
}

function notifyDarwin(title, body, sound, env, exec) {
	const bin = macNotifierPath(env);
	if (bin) {
		const args = ["-title", title, "-message", body];
		if (sound) args.push("-sound", sound);
		exec(bin, args, () => {});
		return;
	}
	// Built-in fallback on macOS.
	const script =
		"on run argv\n" +
		"  display notification (item 1 of argv) with title (item 2 of argv)\n" +
		"end run";
	exec("osascript", ["-e", script, body, title], () => {});
}

function notifyLinux(title, body, _sound, exec) {
	// notify-send ships with libnotify; if it is absent this is a quiet no-op.
	exec("notify-send", ["-a", "socius-engine", title, body], () => {});
}

function notifyWindows(title, body, _sound, env, spawnImpl) {
	const script = [
		"Add-Type -AssemblyName System.Windows.Forms",
		"Add-Type -AssemblyName System.Drawing",
		"$n = New-Object System.Windows.Forms.NotifyIcon",
		"$n.Icon = [System.Drawing.SystemIcons]::Information",
		"$n.Visible = $true",
		"$n.ShowBalloonTip(4000, $env:PI_NOTIFY_TITLE, $env:PI_NOTIFY_BODY, [System.Windows.Forms.ToolTipIcon]::Info)",
		"Start-Sleep -Milliseconds 800",
		"$n.Dispose()",
	].join("; ");
	const child = spawnImpl("powershell.exe", ["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script], {
		env: { ...env, PI_NOTIFY_TITLE: title, PI_NOTIFY_BODY: body },
		detached: true,
		stdio: "ignore",
	});
	child.on("error", () => {});
	child.unref();
}

function terminalNotify(title, body, tty, write) {
	// OSC 777 works in Ghostty, iTerm2, WezTerm, rxvt-unicode; other terminals ignore it.
	if (!tty) return;
	try {
		write(`\x1b]777;notify;${title};${body}\x07`);
	} catch {
		// best effort
	}
}

/**
 * Deliver one notification. Exposed with injectable platform/exec primitives so tests
 * can verify dispatch and deduplication without spawning real OS commands.
 */
export function notify({
	title,
	body,
	sound = null,
	osc = true,
	platform = process.platform,
	env = process.env,
	now = Date.now(),
	tty = Boolean(process.stdout.isTTY),
	write = (text) => process.stdout.write(text),
	exec = execFile,
	spawnImpl = spawn,
} = {}) {
	if (disabled(env)) return false;
	const t = clean(title) || "socius-engine";
	const b = clean(body);
	if (!allowDelivery(env, t, b, now)) return false;
	if (osc) terminalNotify(t, b, tty, write);
	if (desktopDisabled(env)) return true;

	if (platform === "darwin") notifyDarwin(t, b, sound, env, exec);
	else if (platform === "linux") notifyLinux(t, b, sound, exec);
	else if (platform === "win32") notifyWindows(t, b, sound, env, spawnImpl);
	return true;
}

function parseArgs(argv) {
	const out = { title: "socius-engine", body: "", sound: null, noOsc: false, noDedupe: false };
	for (let i = 0; i < argv.length; i++) {
		const arg = argv[i];
		const next = () => argv[++i] ?? "";
		if (arg === "--title" || arg === "-t") out.title = next();
		else if (arg.startsWith("--title=")) out.title = arg.slice("--title=".length);
		else if (arg === "--body" || arg === "-b") out.body = next();
		else if (arg.startsWith("--body=")) out.body = arg.slice("--body=".length);
		else if (arg === "--sound" || arg === "-s") out.sound = next() || null;
		else if (arg.startsWith("--sound=")) out.sound = arg.slice("--sound=".length) || null;
		else if (arg === "--no-osc") out.noOsc = true;
		else if (arg === "--no-dedupe") out.noDedupe = true;
	}
	return out;
}

const invokedDirectly = (() => {
	try {
		return process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
	} catch {
		return false;
	}
})();

if (invokedDirectly) {
	const args = parseArgs(process.argv.slice(2));
	const env = args.noDedupe ? { ...process.env, PI_NOTIFY_DEDUP: "0" } : process.env;
	notify({ title: args.title, body: args.body, sound: args.sound, osc: !args.noOsc, env });
}
