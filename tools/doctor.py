#!/usr/bin/env python3
"""Human-first local prerequisite check for socius-engine (stdlib only).

Prints one line per prerequisite with ``OK`` or ``MISSING`` and a concrete fix for each missing
item. Required vs optional is marked on every line; the exit code is non-zero only when a required
prerequisite is missing. Never prints ``.env`` values and needs no outbound network access.
"""

import argparse
import os
import shutil
import socket
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union
from urllib.parse import urlparse

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
OK, MISSING = "OK", "MISSING"

REQUIRED_ENV_KEYS = (
    "NEO4J_URI",
    "NEO4J_USER",
    "NEO4J_PASSWORD",
    "NEO4J_DATABASE",
    "LLM_BASE_URL",
    "LLM_MODEL_ALIAS",
    "LLM_SYSTEM2_BASE_URL",
    "LLM_SYSTEM2_MODEL_ALIAS",
)

NOT_NEEDED_FAST = "not needed for make test-fast or the mock loop"


@dataclass(frozen=True)
class Check:
    """One prerequisite result (rendered as a single line)."""

    name: str
    required: bool
    status: str
    detail: str
    fix: str = ""

    def line(self) -> str:
        kind = "required" if self.required else "optional"
        text = f"{self.status:<7} {self.name} ({kind}): {self.detail}"
        if self.status == MISSING and self.fix:
            text += f" | fix: {self.fix}"
        return text.replace("\n", " ")


def _ok(name: str, required: bool, detail: str) -> Check:
    return Check(name, required, OK, detail)


def _missing(name: str, required: bool, detail: str, fix: str) -> Check:
    return Check(name, required, MISSING, detail, fix)


def exit_code(checks: Sequence[Check]) -> int:
    """Non-zero only when a required prerequisite is missing."""
    return 1 if any(check.required and check.status != OK for check in checks) else 0


def _which(
    name: str,
    env: Optional[Mapping[str, str]],
    which: Optional[Callable[..., Optional[str]]],
) -> Optional[str]:
    if which is not None:
        return which(name)
    path = env.get("PATH") if env is not None else None
    return shutil.which(name, path=path)


def _first_line(value: Any) -> str:
    text = (value or "").strip()
    return text.splitlines()[0].strip() if text else ""


def _version_of(argv: Sequence[str], runner: Optional[Callable[..., Any]]) -> str:
    run = runner or subprocess.run
    try:
        result = run(list(argv), capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    if getattr(result, "returncode", 1) != 0:
        return ""
    return _first_line(getattr(result, "stdout", "") or getattr(result, "stderr", ""))


def _display(root: Path, path: Union[Path, str]) -> str:
    try:
        return str(Path(path).relative_to(root))
    except ValueError:
        return str(path)


def parse_env_file(path: Path) -> Dict[str, str]:
    """Parse ``KEY=VALUE`` lines from a dotenv file without evaluating or printing values."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
    except OSError:
        return {}
    values: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        values[key] = value
    return values


def check_uv(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    which: Optional[Callable[..., Optional[str]]] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> Check:
    candidates = (root / ".runtime" / "bin" / "uv.exe", root / ".runtime" / "bin" / "uv")
    path = next((str(candidate) for candidate in candidates if candidate.is_file()), None)
    if path is None:
        path = _which("uv", env, which)
    if not path:
        return _missing(
            "uv/runtime",
            True,
            "uv not found (.runtime/bin or PATH)",
            "install uv (https://docs.astral.sh/uv/) or restore the bundled .runtime/bin/uv; "
            "then run make bootstrap",
        )
    version = _version_of([path, "--version"], runner)
    detail = _display(root, path) + (f" ({version})" if version else "")
    return _ok("uv/runtime", True, detail)


def check_venv(root: Path, *, runner: Optional[Callable[..., Any]] = None) -> Check:
    python = root / ".venv" / "bin" / "python"
    if not python.is_file():
        python = root / ".venv" / "Scripts" / "python.exe"
    if not python.is_file():
        return _missing(
            "venv synced",
            True,
            "no Python in .venv",
            "make bootstrap (runs uv sync --frozen) or uv sync --frozen",
        )
    run = runner or subprocess.run
    try:
        result = run(
            [str(python), "-c", "import pydantic, neo4j, pytest"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        imports_ok = getattr(result, "returncode", 1) == 0
    except (OSError, subprocess.SubprocessError):
        imports_ok = False
    if not imports_ok:
        return _missing(
            "venv synced",
            True,
            f"{_display(root, python)} exists but core imports failed (pydantic, neo4j, pytest)",
            "make bootstrap (uv sync --frozen)",
        )
    return _ok("venv synced", True, f"{_display(root, python)} (core imports OK)")


def check_env(root: Path) -> Check:
    path = root / ".env"
    if not path.is_file():
        return _missing(
            ".env",
            True,
            ".env not found",
            "cp .env.example .env (or run make bootstrap)",
        )
    values = parse_env_file(path)
    missing = [key for key in REQUIRED_ENV_KEYS if not values.get(key, "").strip()]
    if missing:
        return _missing(
            ".env",
            True,
            "missing or empty required keys: " + ", ".join(missing),
            "set them in .env (see .env.example) or run make bootstrap",
        )
    return _ok(".env", True, f"all {len(REQUIRED_ENV_KEYS)} required keys present")


def _is_loopback(host: str) -> bool:
    lowered = host.lower()
    return lowered in {"localhost", "127.0.0.1", "::1"} or lowered.startswith("127.")


def _neo4j_target(uri: str) -> Optional[Tuple[str, int]]:
    candidate = uri if "://" in uri else "bolt://" + uri
    try:
        parsed = urlparse(candidate)
        host = parsed.hostname
        port = parsed.port or 7687
    except ValueError:
        return None
    if not host:
        return None
    return host, port


def check_neo4j(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    env_values: Optional[Mapping[str, str]] = None,
    timeout: float = 0.5,
    connect: Optional[Callable[..., Any]] = None,
) -> Check:
    env_map = os.environ if env is None else env
    values = parse_env_file(root / ".env") if env_values is None else env_values
    uri = values.get("NEO4J_URI", "").strip() or env_map.get("NEO4J_URI", "").strip()
    if not uri:
        return _missing(
            "Neo4j",
            False,
            f"NEO4J_URI not configured ({NOT_NEEDED_FAST})",
            "set NEO4J_URI in .env and run `make up`",
        )
    target = _neo4j_target(uri)
    if target is None:
        return _missing(
            "Neo4j",
            False,
            f"NEO4J_URI has no usable host:port ({NOT_NEEDED_FAST})",
            "set NEO4J_URI=bolt://localhost:7687 in .env and run `make up`",
        )
    host, port = target
    if not _is_loopback(host):
        return _ok(
            "Neo4j",
            False,
            f"configured at {host}:{port}; non-local probe skipped ({NOT_NEEDED_FAST})",
        )
    probe = connect or socket.create_connection
    try:
        with closing(probe((host, port), timeout=timeout)):
            reachable = True
    except OSError:
        reachable = False
    if not reachable:
        return _missing(
            "Neo4j",
            False,
            f"not reachable at {host}:{port} ({NOT_NEEDED_FAST})",
            "make up",
        )
    return _ok("Neo4j", False, f"reachable at {host}:{port} ({NOT_NEEDED_FAST})")


def default_docker_endpoint(
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[str, str]:
    """Return ``(kind, target)`` for DOCKER_HOST or the platform default socket."""
    env_map = os.environ if env is None else env
    docker_host = env_map.get("DOCKER_HOST", "").strip()
    if docker_host:
        if docker_host.startswith("unix://"):
            return "unix", os.path.expanduser(docker_host[len("unix://") :])
        if docker_host.startswith("npipe://"):
            return "npipe", docker_host[len("npipe://") :]
        if docker_host.startswith("tcp://"):
            try:
                parsed = urlparse(docker_host)
                host = parsed.hostname or ""
                port = parsed.port or 0
            except ValueError:
                return "unknown", ""
            return "tcp", f"{host}:{port}" if host and port else ""
        return "unknown", ""
    if sys.platform.startswith("win"):
        return "npipe", "//./pipe/docker_engine"
    if sys.platform == "darwin":
        return "unix", os.path.expanduser("~/.docker/run/docker.sock")
    return "unix", "/var/run/docker.sock"


def _docker_endpoint_present(kind: str, target: str, *, timeout: float = 0.5) -> bool:
    if kind == "unix":
        return os.path.exists(target)
    if kind == "npipe":
        if not sys.platform.startswith("win"):
            return bool(target)
        return os.path.exists(target.replace("/", "\\"))
    if kind == "tcp":
        host, _, port = target.rpartition(":")
        host = host.strip("[]")
        if not host or not port:
            return False
        if not _is_loopback(host):
            return True
        try:
            with closing(socket.create_connection((host, int(port)), timeout=timeout)):
                return True
        except (OSError, ValueError):
            return False
    return False


def check_docker(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    which: Optional[Callable[..., Optional[str]]] = None,
) -> Check:
    env_map = os.environ if env is None else env
    cli = _which("docker", env_map, which)
    kind, target = default_docker_endpoint(env_map)
    present = bool(target) and _docker_endpoint_present(kind, target)
    note = "not needed for make test-fast"
    if cli and present:
        return _ok("Docker", False, f"CLI {cli}; {kind} endpoint {target} ({note})")
    problems = []
    if not cli:
        problems.append("docker CLI not found on PATH")
    if not present:
        endpoint = target or "unavailable"
        problems.append(f"{kind} endpoint not available: {endpoint}")
    return _missing(
        "Docker",
        False,
        "; ".join(problems) + f" ({note})",
        "start Docker Desktop and run `make up`",
    )


def check_node(
    *,
    env: Optional[Mapping[str, str]] = None,
    which: Optional[Callable[..., Optional[str]]] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> Check:
    env_map = os.environ if env is None else env
    node = _which("node", env_map, which)
    npm = _which("npm", env_map, which)
    if not node and not npm:
        return _missing(
            "node toolchain",
            False,
            "node and npm not found on PATH",
            "install Node 22 (https://nodejs.org/) or skip extension tests",
        )
    parts = []
    if node:
        version = _version_of([node, "--version"], runner)
        parts.append("node " + (version or node))
    else:
        parts.append("node not found on PATH")
    if npm:
        version = _version_of([npm, "--version"], runner)
        parts.append("npm " + (version or npm))
    else:
        parts.append("npm not found on PATH")
    detail = "; ".join(parts)
    if node and npm:
        return _ok("node toolchain", False, detail)
    return _missing(
        "node toolchain",
        False,
        detail,
        "install Node 22 (https://nodejs.org/) or skip extension tests",
    )


def check_git(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    which: Optional[Callable[..., Optional[str]]] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> Check:
    env_map = os.environ if env is None else env
    git = _which("git", env_map, which)
    if not git:
        return _missing(
            "git worktree",
            True,
            "git not found on PATH",
            "install git (https://git-scm.com/) and run from a repository clone/worktree",
        )
    run = runner or subprocess.run

    def _git(*args: str) -> Any:
        return run(
            [git, "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )

    try:
        inside = _git("rev-parse", "--is-inside-work-tree")
    except (OSError, subprocess.SubprocessError):
        inside = None
    if (
        inside is None
        or getattr(inside, "returncode", 1) != 0
        or (getattr(inside, "stdout", "") or "").strip() != "true"
    ):
        return _missing(
            "git worktree",
            True,
            f"{root} is not inside a git worktree",
            "run from the repository clone or a feature worktree "
            "(automation/workflow/worktree.sh)",
        )
    branch = ""
    branch_result = _git("branch", "--show-current")
    if getattr(branch_result, "returncode", 1) == 0:
        branch = (getattr(branch_result, "stdout", "") or "").strip()
    if not branch:
        symbolic = _git("symbolic-ref", "--short", "HEAD")
        if getattr(symbolic, "returncode", 1) == 0:
            branch = (getattr(symbolic, "stdout", "") or "").strip()
    if not branch:
        return _missing(
            "git worktree",
            True,
            f"{root} is a worktree but HEAD is detached (no branch)",
            "checkout a branch (git switch main) or create a feature worktree",
        )
    status = _git("status", "--porcelain")
    if getattr(status, "returncode", 1) != 0:
        return _missing(
            "git worktree",
            True,
            "git status failed",
            "repair the git worktree (git status) and retry",
        )
    changed = len(
        [line for line in (getattr(status, "stdout", "") or "").splitlines() if line.strip()]
    )
    if changed:
        return _ok(
            "git worktree",
            True,
            f"branch {branch}; {changed} uncommitted change(s) — commit or stash before a gate",
        )
    return _ok("git worktree", True, f"branch {branch}; clean")


def run_checks(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    timeout: float = 0.5,
    which: Optional[Callable[..., Optional[str]]] = None,
    runner: Optional[Callable[..., Any]] = None,
    connect: Optional[Callable[..., Any]] = None,
) -> List[Check]:
    env_map = dict(os.environ if env is None else env)
    env_values = parse_env_file(root / ".env")
    return [
        check_uv(root, env=env_map, which=which, runner=runner),
        check_venv(root, runner=runner),
        check_env(root),
        check_neo4j(root, env=env_map, env_values=env_values, timeout=timeout, connect=connect),
        check_docker(root, env=env_map, which=which),
        check_node(env=env_map, which=which, runner=runner),
        check_git(root, env=env_map, which=which, runner=runner),
    ]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(DEFAULT_ROOT),
        help="repository root to check (default: this repository)",
    )
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    checks = run_checks(root)
    for check in checks:
        print(check.line())
    missing_required = [check.name for check in checks if check.required and check.status == MISSING]
    missing_optional = [check.name for check in checks if not check.required and check.status == MISSING]
    if missing_required:
        print(f"doctor: missing required prerequisite(s): {', '.join(missing_required)}")
    elif missing_optional:
        print(
            "doctor: all required prerequisites OK; optional missing: "
            f"{', '.join(missing_optional)} (not needed for make test-fast)"
        )
    else:
        print("doctor: all prerequisites OK")
    return exit_code(checks)


if __name__ == "__main__":
    sys.exit(main())
