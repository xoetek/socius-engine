/**
 * Tiny local HTTP/HTTPS CONNECT proxy used by local-sandbox's proxy mode.
 *
 * The sandboxed shell can only reach 127.0.0.1 (the proxy). The proxy runs in
 * the pi process, outside the Seatbelt profile, and asks before forwarding each
 * new destination. HTTP(S) clients that honor *_PROXY work; clients that open
 * raw sockets fail closed because the Seatbelt profile denies direct network.
 *
 * This file lives in lib/ (no index.ts) so pi's extension discovery does not
 * try to load it as an extension.
 */

import * as http from "node:http";
import * as net from "node:net";

export type ProxyAnswer = "allow" | "deny" | "allow-session" | "deny-session";

export interface ProxyRequestInfo {
	host: string;
	port: number;
	label: string;
}

export interface ProxyOptions {
	ask: (request: ProxyRequestInfo) => Promise<ProxyAnswer>;
	denyPorts?: number[];
	denyDomains?: string[];
	allowDomains?: string[];
	onError?: (message: string) => void;
}

export interface NetworkProxy {
	url: string;
	close: () => Promise<void>;
}

function normalizeHost(value: string): string {
	return value.trim().toLowerCase().replace(/^\[|\]$/g, "").replace(/\.$/, "");
}

function domainMatches(host: string, patterns: string[]): boolean {
	const target = normalizeHost(host);
	for (const raw of patterns) {
		const pattern = normalizeHost(raw);
		if (!pattern) continue;
		if (pattern.startsWith("*.")) {
			const base = pattern.slice(2);
			if (target === base || target.endsWith(`.${base}`)) return true;
		} else if (target === pattern || target.endsWith(`.${pattern}`)) {
			return true;
		}
	}
	return false;
}

function isLocalHost(host: string): boolean {
	const value = normalizeHost(host);
	return value === "localhost" || value === "127.0.0.1" || value === "::1" || value === "0.0.0.0";
}

function parseHostPort(value: string, defaultPort: number): { host: string; port: number } | undefined {
	try {
		const url = new URL(`http://${value}`);
		const port = url.port ? Number(url.port) : defaultPort;
		if (!url.hostname || !Number.isInteger(port) || port <= 0 || port > 65535) return undefined;
		return { host: normalizeHost(url.hostname), port };
	} catch {
		return undefined;
	}
}

export async function startNetworkProxy(options: ProxyOptions): Promise<NetworkProxy> {
	const decisions = new Map<string, "allow" | "deny">();
	const denyPorts = new Set(options.denyPorts ?? []);
	const denyDomains = options.denyDomains ?? [];
	const allowDomains = options.allowDomains ?? [];
	const sockets = new Set<net.Socket>();

	const decide = async (host: string, port: number, label: string): Promise<boolean> => {
		if (isLocalHost(host)) return true;
		if (denyPorts.has(port)) return false;
		if (domainMatches(host, denyDomains)) return false;
		if (domainMatches(host, allowDomains)) return true; // pre-approved destination: no prompt

		const key = `${host}:${port}`;
		const cached = decisions.get(key);
		if (cached) return cached === "allow";

		let answer: ProxyAnswer;
		try {
			answer = await options.ask({ host, port, label });
		} catch (error) {
			options.onError?.(`approval failed: ${error instanceof Error ? error.message : String(error)}`);
			return false;
		}

		if (answer === "allow-session") {
			decisions.set(key, "allow");
			return true;
		}
		if (answer === "deny-session") {
			decisions.set(key, "deny");
			return false;
		}
		return answer === "allow";
	};

	const track = (socket: net.Socket) => {
		sockets.add(socket);
		socket.on("close", () => sockets.delete(socket));
	};

	const server = http.createServer((req, res) => {
		void (async () => {
			let url: URL;
			try {
				url = new URL(req.url ?? "");
			} catch {
				res.writeHead(400, { "content-type": "text/plain" });
				res.end("local-sandbox proxy: bad request");
				return;
			}

			if (url.protocol !== "http:") {
				res.writeHead(400, { "content-type": "text/plain" });
				res.end("local-sandbox proxy: only absolute http:// requests and CONNECT are supported");
				return;
			}

			const host = normalizeHost(url.hostname);
			const port = url.port ? Number(url.port) : 80;
			const allowed = await decide(host, port, `${req.method ?? "GET"} ${url.href}`);
			if (!allowed) {
				res.writeHead(403, { "content-type": "text/plain" });
				res.end("local-sandbox proxy: blocked by policy or user");
				return;
			}

			const headers: http.OutgoingHttpHeaders = { ...req.headers };
			delete headers["proxy-connection"];
			delete headers["proxy-authorization"];
			headers.host = url.host;

			const upstream = http.request(
				{
					hostname: host,
					port,
					method: req.method,
					path: `${url.pathname}${url.search}`,
					headers,
				},
				(upstreamRes) => {
					res.writeHead(upstreamRes.statusCode ?? 502, upstreamRes.headers);
					upstreamRes.pipe(res);
				},
			);
			upstream.on("error", (error) => {
				options.onError?.(`upstream ${host}:${port}: ${error.message}`);
				if (!res.headersSent) res.writeHead(502, { "content-type": "text/plain" });
				res.end("local-sandbox proxy: upstream error");
			});
			req.pipe(upstream);
		})();
	});

	server.on("connect", (req, clientSocket, head) => {
		void (async () => {
			const target = parseHostPort(req.url ?? "", 443);
			if (!target) {
				clientSocket.end("HTTP/1.1 400 Bad Request\r\n\r\n");
				return;
			}

			const { host, port } = target;
			const allowed = await decide(host, port, `CONNECT ${host}:${port}`);
			if (!allowed) {
				clientSocket.end("HTTP/1.1 403 Forbidden\r\n\r\n");
				return;
			}

			const upstream = net.connect(port, host, () => {
				clientSocket.write("HTTP/1.1 200 Connection Established\r\n\r\n");
				if (head?.length) upstream.write(head);
				upstream.pipe(clientSocket);
				clientSocket.pipe(upstream);
			});
			track(upstream);
			upstream.on("error", (error) => {
				options.onError?.(`connect ${host}:${port}: ${error.message}`);
				if (!clientSocket.destroyed) clientSocket.end("HTTP/1.1 502 Bad Gateway\r\n\r\n");
			});
			upstream.on("close", () => {
				if (!clientSocket.destroyed) clientSocket.destroy();
			});
			clientSocket.on("error", () => upstream.destroy());
			clientSocket.on("close", () => upstream.destroy());
		})();
	});

	server.on("connection", (socket) => track(socket));
	server.on("clientError", (_error, socket) => {
		if (!socket.destroyed) socket.end("HTTP/1.1 400 Bad Request\r\n\r\n");
	});

	await new Promise<void>((resolve, reject) => {
		server.once("error", reject);
		server.listen(0, "127.0.0.1", () => resolve());
	});

	const address = server.address();
	if (!address || typeof address === "string") {
		await new Promise<void>((resolve) => server.close(() => resolve()));
		throw new Error("proxy failed to bind a local TCP port");
	}

	return {
		url: `http://127.0.0.1:${address.port}`,
		close: async () => {
			for (const socket of sockets) socket.destroy();
			await new Promise<void>((resolve) => server.close(() => resolve()));
		},
	};
}
