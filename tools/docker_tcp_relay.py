#!/usr/bin/env python3
"""TCP -> Unix-socket relay so a sandboxed agent can reach Docker Desktop's daemon.

Docker Desktop 4.x removed the "Expose daemon on tcp://localhost:2375 without TLS" checkbox;
the daemon socket is now only ``~/.docker/run/docker.sock``. A sandbox that cannot connect to
that Unix socket *can* make loopback TCP connections, so this relay binds ``127.0.0.1:2375`` and
forwards each connection to the Unix socket.

Run on the host (NOT inside the sandbox), leave it running:

    python3 tools/docker_tcp_relay.py

Then the other side uses::

    DOCKER_HOST=tcp://localhost:2375

Env overrides: ``DOCKER_RELAY_PORT`` (default 2375), ``DOCKER_SOCKET`` (default
``~/.docker/run/docker.sock``).
"""

from __future__ import annotations

import os
import socket
import threading

HOST = "127.0.0.1"
PORT = int(os.environ.get("DOCKER_RELAY_PORT", "2375"))
SOCK = os.environ.get("DOCKER_SOCKET", os.path.expanduser("~/.docker/run/docker.sock"))


def pump(src: socket.socket, dst: socket.socket) -> None:
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        for sock in (src, dst):
            try:
                sock.close()
            except OSError:
                pass


def handle(client: socket.socket) -> None:
    upstream = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        upstream.connect(SOCK)
    except OSError as exc:
        print(f"[relay] cannot connect to {SOCK}: {exc}", flush=True)
        client.close()
        return
    threading.Thread(target=pump, args=(client, upstream), daemon=True).start()
    threading.Thread(target=pump, args=(upstream, client), daemon=True).start()


def main() -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(64)
    print(f"[relay] {HOST}:{PORT} -> {SOCK}", flush=True)
    while True:
        client, _ = server.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()


if __name__ == "__main__":
    main()
