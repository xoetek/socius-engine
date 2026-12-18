/**
 * Platform-neutral path policy helpers shared by the extension and its backends.
 *
 * Everything here works on macOS, Linux and Windows:
 *  - `~` expands to the user's home directory;
 *  - relative paths resolve from the working directory;
 *  - POSIX-flavoured paths in a shared config (`/tmp`, `/c/Users/me`) map onto
 *    native Windows paths;
 *  - symlinks are resolved before matching (`/tmp` -> `/private/tmp` on macOS);
 *  - comparisons are case-insensitive on Windows and separator-insensitive on
 *    both sides;
 *  - `*` / `?` patterns are globs for the tool layer only.
 *
 * The kernel backends (Seatbelt, bubblewrap) take literal paths; glob patterns
 * are enforced by the `tool_call` layer in `index.ts`.
 */

import { createHash } from "node:crypto";
import { accessSync, constants as fsConstants, existsSync, readdirSync, realpathSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { basename, delimiter, dirname, join, resolve as resolvePath } from "node:path";

export const IS_WINDOWS = process.platform === "win32";

export const hasGlob = (p: string) => p.includes("*") || p.includes("?");

export function errorCode(error: unknown): string {
	return typeof error === "object" && error !== null && "code" in error ? String((error as { code: unknown }).code) : String(error);
}

/** POSIX-flavoured paths in a shared config file mean something on Windows too. */
function expandPosixOnWindows(p: string): string | undefined {
	if (!IS_WINDOWS || !p.startsWith("/")) return undefined;
	if (p === "/tmp") return tmpdir();
	if (p.startsWith("/tmp/")) return join(tmpdir(), p.slice(5));
	if (p === "/dev/null") return "NUL";
	const drive = /^\/([a-zA-Z])(?:\/|$)/.exec(p);
	if (drive) {
		const rest = p.slice(2).replace(/\//g, "\\").replace(/^\\+/, "").replace(/\\+$/, "");
		return rest ? `${drive[1].toUpperCase()}:\\${rest}` : `${drive[1].toUpperCase()}:\\`;
	}
	return undefined;
}

export function expand(p: string, cwd: string): string {
	if (p === "~") return homedir();
	if (p.startsWith("~/") || p.startsWith("~\\")) return join(homedir(), p.slice(2));
	const mapped = expandPosixOnWindows(p);
	if (mapped) return mapped;
	return resolvePath(cwd, p);
}

/**
 * Resolve symlinks. For a path that does not exist yet, resolve the deepest
 * existing ancestor and re-join the missing components, so a policy can be
 * evaluated for paths the sandbox has not created.
 */
export function realPath(p: string): string {
	const missing: string[] = [];
	let current = p;
	for (let depth = 0; depth < 256; depth += 1) {
		try {
			const real = realpathSync.native(current);
			return missing.length ? join(real, ...missing.slice().reverse()) : real;
		} catch {
			const parent = dirname(current);
			if (parent === current) return p;
			missing.push(basename(current));
			current = parent;
		}
	}
	return p;
}

/** Windows compares paths case-insensitively; POSIX compares them byte for byte. */
export function normalizeForMatch(p: string): string {
	if (!IS_WINDOWS) return p;
	return p.replace(/\\/g, "/").toLowerCase();
}

/** True when `p` is `prefix` itself or lies below it. Separator aware, ignores trailing slashes. */
export function isUnder(p: string, prefix: string): boolean {
	const target = normalizeForMatch(p);
	let base = normalizeForMatch(prefix);
	if (base.length > 1) base = base.replace(/\/+$/, "");
	if (base === "" || base === "/") return target.startsWith("/");
	if (/^[a-z]:$/.test(base)) base = `${base}/`;
	if (/^[a-z]:\/$/.test(base)) return target.startsWith(base);
	return target === base || target.startsWith(`${base}/`);
}

export function globToRegExp(pattern: string): RegExp {
	const source = normalizeForMatch(pattern)
		.replace(/[.+^${}()|[\]\\]/g, "\\$&")
		.replace(/\*/g, ".*")
		.replace(/\?/g, ".");
	// Windows compares paths (and variable names) case-insensitively.
	return new RegExp(`^${source}$`, IS_WINDOWS ? "i" : "");
}

export function matches(p: string, patterns: string[], cwd: string): boolean {
	const target = normalizeForMatch(p);
	return patterns.some((raw) => {
		const full = expand(raw, cwd);
		if (hasGlob(raw)) return globToRegExp(full).test(target) || globToRegExp(raw).test(target);
		return isUnder(p, full);
	});
}

/** Same as matches(), but resolves symlinks on both sides (/tmp vs /private/tmp). */
export function matchesReal(p: string, patterns: string[], cwd: string): boolean {
	return matches(
		realPath(p),
		patterns.map((raw) => (hasGlob(raw) ? raw : realPath(expand(raw, cwd)))),
		cwd,
	);
}

/** Expanded, symlink-resolved literal paths (glob patterns are dropped). */
export function literalPaths(patterns: string[], cwd: string): string[] {
	return patterns.filter((raw) => !hasGlob(raw)).map((raw) => realPath(expand(raw, cwd)));
}

/** Locate an executable on PATH without spawning a shell. */
export function whichSync(name: string): string | null {
	const dirs = (process.env.PATH ?? "").split(delimiter).filter(Boolean);
	const extensions = IS_WINDOWS ? (process.env.PATHEXT ?? ".EXE;.CMD;.BAT;.COM").split(";").filter(Boolean) : [""];
	for (const dir of dirs) {
		for (const extension of extensions) {
			const candidate = join(dir, IS_WINDOWS ? `${name}${extension.toLowerCase()}` : name);
			try {
				accessSync(candidate, fsConstants.X_OK);
				return candidate;
			} catch {
				// Keep looking.
			}
		}
	}
	return null;
}

/** Nearest project policy, walking up like .gitignore / AGENTS.md discovery. */
export function findProjectConfig(cwd: string, name = "local-sandbox.json"): string | null {
	let current = resolvePath(cwd);
	while (true) {
		const candidate = join(current, ".pi", name);
		if (existsSync(candidate)) return candidate;
		const parent = dirname(current);
		if (parent === current) return null;
		current = parent;
	}
}

/** One profile/socket per pi process + working directory (+ network variant). */
export function sessionPath(dir: string, cwd: string, suffix: string, extension: string): string {
	const key = createHash("sha256").update(realPath(cwd)).digest("hex").slice(0, 12);
	return join(dir, `pi-sandbox-${process.pid}-${key}${suffix}${extension}`);
}

/** Drop files belonging to pi processes that have exited. */
export function pruneSessionFiles(dir: string): void {
	try {
		for (const file of readdirSync(dir)) {
			const pid = Number(/^pi-sandbox-(\d+)-/.exec(file)?.[1]);
			if (!pid || pid === process.pid) continue;
			try {
				process.kill(pid, 0);
			} catch {
				rmSync(join(dir, file), { force: true });
			}
		}
	} catch {
		// Directory unreadable: nothing to prune.
	}
}
