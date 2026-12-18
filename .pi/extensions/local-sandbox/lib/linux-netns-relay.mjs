#!/usr/bin/env node
/**
 * Runs *inside* a bubblewrap network namespace (`--unshare-net`).
 *
 * Bubblewrap gives the new namespace a working loopback interface but no route
 * to the host, so the approval proxy (which runs in pi's process, outside the
 * sandbox) is reached through a Unix socket that the proxy also listens on.
 *
 * This relay:
 *   1. listens on 127.0.0.1:<ephemeral> inside the namespace;
 *   2. forwards every connection to the proxy's Unix socket;
 *   3. spawns the requested command with *_PROXY pointed at itself.
 *
 * Only the bytes are forwarded, so both plain HTTP and HTTPS `CONNECT` work.
 * Clients that ignore proxy variables simply cannot reach the network, which is
 * the fail-closed behaviour of proxy mode.
 *
 * Usage: node linux-netns-relay.mjs <unix-socket> <shell> -c <command>
 */

import { spawn } from "node:child_process";
import * as net from "node:net";
import { constants as osConstants } from "node:os";

const [unixSocketPath, ...command] = process.argv.slice(2);

if (!unixSocketPath || command.length === 0) {
	console.error("local-sandbox relay: usage: linux-netns-relay.mjs <unix-socket> <command...>");
	process.exit(2);
}

const sockets = new Set();

const track = (socket) => {
	sockets.add(socket);
	socket.on("close", () => sockets.delete(socket));
	socket.on("error", () => socket.destroy());
};

const server = net.createServer((client) => {
	track(client);
	const upstream = net.connect(unixSocketPath);
	track(upstream);
	client.pipe(upstream);
	upstream.pipe(client);
	client.on("close", () => upstream.destroy());
	upstream.on("close", () => client.destroy());
});

server.on("error", (error) => {
	console.error(`local-sandbox relay: ${error.message}`);
	process.exit(1);
});

server.listen(0, "127.0.0.1", () => {
	const address = server.address();
	if (!address || typeof address === "string") {
		console.error("local-sandbox relay: failed to bind a loopback port");
		process.exit(1);
	}

	const url = `http://127.0.0.1:${address.port}`;
	const env = {
		...process.env,
		HTTP_PROXY: url,
		HTTPS_PROXY: url,
		ALL_PROXY: url,
		http_proxy: url,
		https_proxy: url,
		all_proxy: url,
		NO_PROXY: "localhost,127.0.0.1,::1",
		no_proxy: "localhost,127.0.0.1,::1",
		NODE_USE_ENV_PROXY: "1",
	};

	const child = spawn(command[0], command.slice(1), { stdio: "inherit", env });

	child.on("error", (error) => {
		console.error(`local-sandbox relay: could not start command: ${error.message}`);
		process.exit(1);
	});

	const forward = (signal) => {
		try {
			child.kill(signal);
		} catch {
			// Already gone.
		}
	};
	for (const signal of ["SIGTERM", "SIGINT", "SIGHUP"]) process.on(signal, () => forward(signal));

	child.on("exit", (code, signal) => {
		for (const socket of sockets) socket.destroy();
		server.close();
		if (signal) process.exit(128 + (osConstants.signals[signal] ?? 0));
		process.exit(code ?? 1);
	});
});
