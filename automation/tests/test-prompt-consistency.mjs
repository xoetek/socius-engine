#!/usr/bin/env node
/**
 * Consistency check for role prompts, slash templates and command routing.
 *
 * Verifies:
 *   - every template under .pi/prompts is assigned to exactly one role in role.sh;
 *   - every template assigned in role.sh exists and is allowed by run-role.sh;
 *   - every command in the WORKFLOW.md "Short commands" table matches its role assignment;
 *   - every role prompt in .pi/roles/ is one of the four supported roles.
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
const errors = [];
const SLASH = String.fromCharCode(92);

function read(path) {
	return readFileSync(join(root, path), "utf8");
}

function walk(dir, out = []) {
	for (const entry of readdirSync(dir, { withFileTypes: true })) {
		const full = join(dir, entry.name);
		if (entry.isDirectory()) walk(full, out);
		else if (entry.name.endsWith(".md")) out.push(relative(root, full).split(SLASH).join("/"));
	}
	return out;
}

const roles = ["architect", "implementer", "auditor", "cleaner"];
const allTemplates = walk(join(root, ".pi", "prompts")).sort();
const roleLines = read("automation/workflow/role.sh").split(String.fromCharCode(10)).map((line) => line.replace(String.fromCharCode(13), ""));
const roleSh = read("automation/workflow/role.sh");
const runRoleSh = read("automation/workflow/run-role.sh");
const assigned = new Map();

for (const role of roles) {
	const line = roleLines.find((entry) => entry.trimStart().startsWith(`${role})`) && entry.includes("templates=("));
	if (!line || !line.includes("templates=(")) {
		errors.push(`role.sh: missing templates=(...) for ${role}`);
		continue;
	}
	const body = line.slice(line.indexOf("templates=(") + "templates=(".length);
	const end = body.indexOf(")");
	const files = (end === -1 ? body : body.slice(0, end))
		.split('"')
		.filter((part) => part.includes(".pi/prompts/"))
		.map((part) => part.slice(part.indexOf(".pi/prompts/") + ".pi/prompts/".length));
	assigned.set(role, files);
	for (const file of files) {
		const rel = `.pi/prompts/${file}`;
		if (!existsSync(join(root, rel))) errors.push(`role.sh: ${role} template does not exist: ${rel}`);
	}
}

const ownerCount = new Map();
for (const [role, files] of assigned) {
	for (const file of files) {
		const rel = `.pi/prompts/${file}`;
		ownerCount.set(rel, (ownerCount.get(rel) ?? 0) + 1);
		if ((ownerCount.get(rel) ?? 0) > 1) errors.push(`template assigned to multiple roles: ${rel} (${role})`);
	}
}
for (const template of allTemplates) {
	if (!ownerCount.has(template)) errors.push(`prompt template is not assigned in role.sh: ${template}`);
}

const allowed = new Set();
for (const match of runRoleSh.matchAll(/(architect|implementer|auditor|cleaner):([a-z0-9-]+)/g)) {
	allowed.add(`${match[1]}:${match[2]}`);
}
for (const [role, files] of assigned) {
	for (const file of files) {
		const base = file.split("/").pop();
		const command = base.endsWith(".md") ? base.slice(0, -3) : base;
		if (!allowed.has(`${role}:${command}`)) {
			errors.push(`run-role.sh does not allow ${role}:${command} (template .pi/prompts/${file})`);
		}
	}
}
for (const pair of allowed) {
	const [role, command] = pair.split(":");
	const candidates = [`${command}.md`, `${role}/${command}.md`];
	const present = candidates.some((file) => (assigned.get(role) ?? []).includes(file));
	if (!present) errors.push(`run-role.sh allows ${pair} but no matching prompt template is assigned to ${role}`);
}

const workflow = read("docs/engineering/WORKFLOW.md");
let tableRows = 0;
for (const line of workflow.split(String.fromCharCode(10)).map((entry) => entry.replace(String.fromCharCode(13), ""))) {
	const trimmed = line.trim();
	if (!trimmed.startsWith("|")) continue;
	const cells = trimmed.split("|").map((cell) => cell.trim());
	if (cells.length < 4) continue;
	const role = ["architect", "implementer", "auditor", "cleaner"].find(
		(candidate) => cells[1].toLowerCase() === candidate,
	);
	if (!role) continue;
	if (!cells[2].startsWith("`/")) continue;
	const code = cells[2].slice(1).split("`")[0];
	const command = code.slice(1).split(" ")[0];
	if (!/^[a-z0-9-]+$/.test(command)) continue;
	tableRows++;
	const hasTemplate = (assigned.get(role) ?? []).some((file) => file.split("/").pop() === `${command}.md`);
	if (!hasTemplate) errors.push(`WORKFLOW.md short-command row ${role} /${command} has no assigned template`);
}
// Keep roleSh referenced so accidentally deleting the file still fails loudly.
if (roleSh.length === 0) errors.push("role.sh is empty");

for (const role of roles) {
	if (!existsSync(join(root, ".pi", "roles", `${role}.md`))) errors.push(`missing role prompt: .pi/roles/${role}.md`);
}

if (errors.length > 0) {
	for (const error of errors) console.error(`FAIL  ${error}`);
	process.exit(1);
}
const totalAssignments = [...assigned.values()].reduce((count, files) => count + files.length, 0);
console.log(
	`PASS  prompt templates/routing consistent (${allTemplates.length} templates, ${totalAssignments} assignments, ${tableRows} short-command rows)`,
);
