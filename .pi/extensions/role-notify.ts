/**
 * Role notifications for the socius-engine workflow.
 *
 * `scripts/role.sh` exports PI_ROLE before launching a role session. When that
 * session settles (no more automatic work), show a terminal/desktop notification.
 * Subagent children inherit PI_ROLE but also PI_SUBAGENT_AGENT; skip them so
 * impl-* workers do not spam the desktop.
 */

import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const MESSAGES: Record<string, string> = {
  architect: "gate ready for review",
  implementer: "implementation pass finished",
  auditor: "audit verdict written",
  cleaner: "cleanup pass finished",
};

const SOUNDS: Record<string, string> = {
  architect: "Glass.aiff",
  implementer: "Ping.aiff",
  auditor: "Funk.aiff",
  cleaner: "Pop.aiff",
};

function terminalNotify(title: string, body: string): void {
  // OSC 777 works in Ghostty, iTerm2, WezTerm, and rxvt-unicode.
  process.stdout.write(`\x1b]777;notify;${title};${body}\x07`);
}

function appleScriptString(value: string): string {
  return value.replace(/\\/g, "\\\\").replace(/"/g, '\\"');
}

function soundNotify(role: string): void {
  if (process.env.PI_ROLE_SOUND === "0") return;
  if (process.platform === "darwin") {
    const sound = SOUNDS[role] ?? "Glass.aiff";
    execFile("afplay", [`/System/Library/Sounds/${sound}`], () => {
      // Sound is best-effort; never affect the session.
    });
  } else {
    // Terminal bell fallback on platforms without afplay.
    process.stdout.write("\x07");
  }
}

const DEFAULT_ICON = fileURLToPath(new URL("../assets/socius-icon.png", import.meta.url));

function osascriptNotify(title: string, body: string): void {
  const script = [
    "display notification",
    `\"${appleScriptString(body)}\"`,
    "with title",
    `\"${appleScriptString(title)}\"`,
  ].join(" ");
  execFile("osascript", ["-e", script], () => {
    // Notifications are best-effort; never affect the session.
  });
}

function desktopNotify(title: string, body: string): void {
  if (process.platform !== "darwin") return;

  const icon = process.env.PI_NOTIFY_ICON || DEFAULT_ICON;
  const args = ["-title", title, "-message", body];
  if (existsSync(icon)) args.push("-appIcon", icon);

  // terminal-notifier supports a custom icon; osascript does not.
  // Fall back to osascript when the tool is absent.
  execFile("terminal-notifier", args, (error) => {
    if (error) osascriptNotify(title, body);
  });
}

export default function (pi: ExtensionAPI) {
  pi.on("agent_settled", async (event, ctx) => {
    if (event.aborted) return;
    if (process.env.PI_SUBAGENT_AGENT) return;

    const role = process.env.PI_ROLE;
    if (!role) return;

    const body = MESSAGES[role] ?? "ready for input";
    const title = `socius-engine: ${role}`;
    ctx.ui.notify(`${role}: ${body}`, "info");
    terminalNotify(title, body);
    soundNotify(role);
    desktopNotify(title, body);
  });
}
