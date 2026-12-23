#!/usr/bin/env node
/**
 * Shared gate-key sanitiser for state-dir derivation.
 *
 * Imported by gate-supervisor.mjs; also usable as a CLI so gate-loop.sh derives the
 * exact same state-dir key: node automation/workflow/gate-key.mjs "<gate>"
 */
import { realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

export function sanitizeGate(gate) {
	return String(gate || "no-gate").replace(/[^\w.-]+/g, "_");
}

function normalizeReal(path) {
	try {
		return realpathSync(path);
	} catch {
		return path;
	}
}

function isDirectInvocation() {
	const argv1 = process.argv[1];
	if (!argv1) return false;
	const self = fileURLToPath(import.meta.url);
	let a = normalizeReal(argv1);
	let b = normalizeReal(self);
	if (process.platform === "win32") {
		a = a.toLowerCase();
		b = b.toLowerCase();
	}
	return a === b;
}

if (isDirectInvocation()) {
	process.stdout.write(`${sanitizeGate(process.argv[2] ?? "")}\n`);
}
