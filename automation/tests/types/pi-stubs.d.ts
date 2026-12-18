/**
 * Minimal type declarations for the Pi extension host modules.
 *
 * The real packages live in the installed Pi runtime. These stubs exist only so
 * `tsc --strict` can typecheck the repo-local extensions in CI without pull-ing
 * the whole Pi runtime into the repository. They model the callbacks we rely on
 * closely enough to catch wrong argument shapes and missing config fields.
 */

declare module "@earendil-works/pi-coding-agent" {
	export interface ToolExecuteParams {
		agent?: string;
		task?: string;
		tasks?: Array<{ agent?: string; task: string; cwd?: string }>;
		chain?: Array<{ agent?: string; task: string; cwd?: string }>;
		domen?: never;
		cwd?: string;
		agentScope?: "user" | "project" | "both";
		concurrency?: number;
		confirmProjectAgents?: boolean;
		[k: string]: any;
	}
	export interface BashOperations {
		exec(command: string, cwd: string, options?: any): Promise<any>;
	}
	export interface ExtensionContext {
		hasUI?: boolean;
		cwd: string;
		ui: any;
		isIdle?: () => boolean;
		isProjectTrusted(): boolean;
		model?: any;
		thinkingLevel?: any;
		[key: string]: any;
	}
	export interface ExtensionToolContext extends ExtensionContext {
		[k: string]: any;
	}
	export interface ExtensionAPI {
		on(event: string, handler: (...args: any[]) => any): void;
		registerFlag(name: string, options: { description?: string; type?: string; default?: any; [k: string]: any }): void;
		getFlag(name: string): any;
		getCommands(): Array<{ name: string; source?: string; sourceInfo?: { path?: string } }>;
		registerTool(tool: {
			name: string;
			label?: string;
			description: string;
			parameters?: any;
			promptSnippet?: string;
			promptGuidelines?: string[];
			execute(
				toolCallId: string,
				params: ToolExecuteParams,
				signal: any,
				onUpdate: (partial: any) => void,
				ctx: ExtensionToolContext,
			): Promise<any> | any;
			renderCall?(args: any, theme: any, context?: any): any;
			renderResult?(result: any, options: { expanded?: boolean }, theme: any, context?: any): any;
			[k: string]: any;
		}): void;
		registerCommand(
			name: string,
			options: { description?: string; handler: (args: string, ctx: ExtensionContext) => any },
		): void;
		sendMessage(message: any, options?: any): void;
	}
	export function createBashToolDefinition(cwd: string, options?: { operations?: BashOperations }): any;
	export function createLocalBashOperations(options?: { shellPath?: string }): BashOperations;
	export function getAgentDir(): string;
	export const CONFIG_DIR_NAME: string;
	export function formatReadLineRange(offset?: unknown, limit?: unknown): string;
	export function getMarkdownTheme(): any;
	export function parseFrontmatter<T = Record<string, unknown>>(content: string): { frontmatter: T; body: string };
}

declare module "@earendil-works/pi-agent-core" {
	export interface AgentToolResult<T = unknown> {
		content: Array<{ type: string; text?: string }>;
		details?: T;
		isError?: boolean;
		[key: string]: any;
	}
}

declare module "@earendil-works/pi-ai" {
	export type Message = any;
	export function StringEnum<T extends readonly string[]>(values: T, options?: any): any;
}

declare module "@earendil-works/pi-tui" {
	export class Container {
		addChild(child: any): void;
		[key: string]: any;
	}
	export class Markdown {
		constructor(...args: any[]);
		[key: string]: any;
	}
	export class Spacer {
		constructor(...args: any[]);
		[key: string]: any;
	}
	export class Text {
		constructor(...args: any[]);
		[key: string]: any;
	}
}

declare module "typebox" {
	export const Type: any;
}
