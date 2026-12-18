/**
 * Fallback backend for platforms without an applicable kernel sandbox
 * (Windows, or a macOS/Linux host where the native helper is missing).
 *
 * It never arms layer 1: the extension keeps enforcing the path policy for
 * pi's non-shell tools (layer 2) and reports clearly that shell commands run
 * with the surrounding OS permissions. Set `"requireKernelSandbox": true` to
 * refuse shell commands instead.
 */

import type { PrepareResult, SandboxBackend, WrapRequest, WrapResult } from "./types.ts";

export class NullBackend implements SandboxBackend {
	readonly id = "none" as const;
	readonly label = `no kernel sandbox (${process.platform})`;
	readonly capabilities = { filesystem: false, network: false, portFilter: false, proxy: false };
	readonly supported = true;

	constructor(private readonly reason?: string) {}

	prepare(): PrepareResult {
		return { ok: false, warnings: this.reason ? [this.reason] : [], available: new Set() };
	}

	wrap(_request: WrapRequest): WrapResult {
		throw new Error(`local-sandbox: no kernel sandbox backend is available on ${process.platform}`);
	}

	dispose(): void {
		// Nothing to release.
	}
}
