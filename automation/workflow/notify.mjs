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
 *   PI_NOTIFY_BIN         macOS terminal-notifier/notifier binary override
 */

import { execFile, spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_FIELD = 500;

function clean(value) {
	return String(value ?? "")
		.replace(/[\u0000-\u001f\u007f]/g, " ")
		.replace(/\s+/g, " ")
		.trim()
		.slice(0, MAX_FIELD);
}

function disabled() {
	return process.env.PI_NOTIFY === "0" || process.env.PI_NOTIFY === "false";
}

function desktopDisabled() {
	return process.env.PI_NOTIFY_DESKTOP === "0" || process.env.PI_NOTIFY_DESKTOP === "false";
}

function macNotifierPath() {
	const explicit = process.env.PI_NOTIFY_BIN;
	if (explicit && existsSync(explicit)) return explicit;
	const app = join(homedir(), ".pi/agent/SociusNotifier.app/Contents/MacOS/terminal-notifier");
	if (existsSync(app)) return app;
	return null;
}

function notifyDarwin(title, body, sound) {
	const bin = macNotifierPath();
	if (bin) {
		const args = ["-title", title, "-message", body];
		if (sound) args.push("-sound", sound);
		execFile(bin, args, () => {});
		return;
	}
	// Built-in fallback on macOS.
	const script =
		"on run argv\n" +
		"  display notification (item 1 of argv) with title (item 2 of argv)\n" +
		"end run";
	execFile("osascript", ["-e", script, body, title], () => {});
}

function notifyLinux(title, body, _sound) {
	// notify-send ships with libnotify; if it is absent this is a quiet no-op.
	execFile("notify-send", ["-a", "socius-engine", title, body], () => {});
}

function notifyWindows(title, body, _sound) {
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
	const child = spawn(
		"powershell.exe",
		["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script],
		{
			env: { ...process.env, PI_NOTIFY_TITLE: title, PI_NOTIFY_BODY: body },
			detached: true,
			stdio: "ignore",
		},
	);
	child.on("error", () => {});
	child.unref();
}

function terminalNotify(title, body) {
	// OSC 777 works in Ghostty, iTerm2, WezTerm, rxvt-unicode; other terminals ignore it.
	if (!process.stdout.isTTY) return;
	try {
		process.stdout.write(`\x1b]777;notify;${title};${body}\x07`);
	} catch {
		// best effort
	}
}

export function notify({ title, body, sound = null, osc = true } = {}) {
	if (disabled()) return;
	const t = clean(title) || "socius-engine";
	const b = clean(body);
	if (osc) terminalNotify(t, b);
	if (desktopDisabled()) return;

	if (process.platform === "darwin") notifyDarwin(t, b, sound);
	else if (process.platform === "linux") notifyLinux(t, b, sound);
	else if (process.platform === "win32") notifyWindows(t, b, sound);
}

function parseArgs(argv) {
	const out = { title: "socius-engine", body: "", sound: null, noOsc: false };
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
	notify({ title: args.title, body: args.body, sound: args.sound, osc: !args.noOsc });
}
