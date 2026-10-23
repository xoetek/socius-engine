/**
 * Role notifications for the socius-engine workflow.
 *
 * scripts/role.sh exports PI_ROLE before launching a role session. On agent_settled
 * show a terminal notification plus a desktop notification from the custom
 * SociusNotifier.app (built by scripts/build-notifier-app.sh).
 */

import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const MESSAGES: Record<string, string> = {
  architect: "gate ready for review",
  implementer: "implementation pass finished",
  auditor: "audit verdict written",
  cleaner: "cleanup pass finished",
};

const SOUNDS: Record<string, string> = {
  architect: "Glass",
  implementer: "Ping",
  auditor: "Funk",
  cleaner: "Pop",
};

const NOTIFIER =
  process.env.PI_NOTIFY_BIN ||
  join(homedir(), ".pi/agent/SociusNotifier.app/Contents/MacOS/terminal-notifier");

function terminalNotify(title: string, body: string): void {
  // OSC 777 works in Ghostty, iTerm2, WezTerm, and rxvt-unicode.
  process.stdout.write(`\x1b]777;notify;${title};${body}\x07`);
}

function desktopNotify(title: string, body: string, sound: string | null): void {
  if (process.platform !== "darwin" || !existsSync(NOTIFIER)) return;
  const args = ["-title", title, "-message", body];
  if (sound) args.push("-sound", sound);
  execFile(NOTIFIER, args, () => {
    // Best-effort; never affect the session.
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
    const sound = process.env.PI_ROLE_SOUND === "0" ? null : (SOUNDS[role] ?? "Glass");
    desktopNotify(title, body, sound);
  });
}
