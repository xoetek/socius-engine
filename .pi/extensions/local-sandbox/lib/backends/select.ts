/**
 * Backend discovery: pick the best kernel sandbox for the current OS, or the
 * explicitly configured one. `none` is a valid choice everywhere (useful for
 * debugging and for disabling only the kernel layer).
 */

import { BubblewrapBackend } from "./bubblewrap.ts";
import { NullBackend } from "./none.ts";
import { SeatbeltBackend } from "./seatbelt.ts";
import type { BackendPreference, SandboxBackend } from "./types.ts";

export function selectBackend(preference: BackendPreference): SandboxBackend {
	if (preference === "none") return new NullBackend('backend is set to "none" in the config');

	if (preference === "seatbelt") {
		if (process.platform === "darwin") return new SeatbeltBackend();
		return new NullBackend(`backend "seatbelt" requires macOS (current platform: ${process.platform})`);
	}

	if (preference === "bubblewrap") {
		if (process.platform === "linux") return new BubblewrapBackend();
		return new NullBackend(`backend "bubblewrap" requires Linux (current platform: ${process.platform})`);
	}

	if (process.platform === "darwin") return new SeatbeltBackend();
	if (process.platform === "linux") return new BubblewrapBackend();
	return new NullBackend(`no kernel sandbox is built into ${process.platform}; the tool path policy still applies`);
}
