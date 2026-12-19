/**
 * Role notifications for the socius-engine workflow.
 *
 * automation/workflow/role.sh exports PI_ROLE before launching a role session. On agent_settled
 * show a UI notification plus a cross-platform OS notification via automation/workflow/notify.mjs
 * (macOS: SociusNotifier.app/osascript, Linux: notify-send, Windows: PowerShell
 * balloon, all platforms: terminal OSC when attached to a TTY).
 */

import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const MESSAGES: Record<string, string> = {
  implementer: "implementation pass finished",
  auditor: "audit verdict written",
  cleaner: "cleanup pass finished",
};

const SOUNDS: Record<string, string> = {
  implementer: "Ping",
  auditor: "Funk",
  cleaner: "Pop",
};

function findNotifier(): string | null {
  const here = dirname(fileURLToPath(import.meta.url));
  const candidates = [
    process.env.PI_CONTRACT_ROOT ? join(process.env.PI_CONTRACT_ROOT, "automation", "workflow", "notify.mjs") : null,
    process.env.PI_GATE_ROOT ? join(process.env.PI_GATE_ROOT, "automation", "workflow", "notify.mjs") : null,
    join(here, "..", "..", "automation", "workflow", "notify.mjs"),
  ];
  for (const candidate of candidates) {
    if (candidate && existsSync(candidate)) return candidate;
  }
  return null;
}

function terminalNotify(title: string, body: string): void {
  if (!process.stdout.isTTY) return;
  // OSC 777 works in Ghostty, iTerm2, WezTerm, and rxvt-unicode.
  process.stdout.write(`\x1b]777;notify;${title};${body}\x07`);
}

function osNotify(title: string, body: string, sound: string | null): void {
  const script = findNotifier();
  if (script) {
    const args = [script, "--title", title, "--body", body];
    if (sound) args.push("--sound", sound);
    const child = spawn(process.execPath, args, { stdio: ["ignore", "ignore", "ignore"] });
    child.on("error", () => {
      terminalNotify(title, body);
    });
    return;
  }
  // Fallback if the shared script is missing (e.g. extension loaded outside the repo).
  terminalNotify(title, body);
}

export default function (pi: ExtensionAPI) {
  pi.on("agent_settled", async (event, ctx) => {
    if (event.aborted) return;
    if (process.env.PI_SUBAGENT_AGENT) return;
    if (process.env.PI_NOTIFY === "0") return;
    // Conductor-driven roles are notified by gate-loop.sh / gate-watch.ts so one transition
    // produces one notification; standalone role sessions still notify.
    if (process.env.PI_CONDUCTOR === "1") return;

    const role = process.env.PI_ROLE;
    if (!role) return;
    // The interactive architect session settles after every response; never self-notify.
    if (role === "architect") return;

    const body = MESSAGES[role] ?? "ready for input";
    const title = `socius-engine: ${role}`;
    ctx.ui.notify(`${role}: ${body}`, "info");
    const sound = process.env.PI_ROLE_SOUND === "0" ? null : (SOUNDS[role] ?? "Glass");
    osNotify(title, body, sound);
  });
}
