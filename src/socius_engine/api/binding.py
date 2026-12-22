"""D58-D5: client control bindings — client identity is distinct from agent identity.

One client controls at most one agent and one agent is controlled by at most one client. A client
that holds no binding is a **spectator**: it may submit events as ``client_id`` (the D58 ingress
attribute), but it has no agent binding and cannot puppet an agent. ``client_id`` never becomes an
``Agent`` and never writes to the graph directly; the agent still acts through S1 -> validator ->
gatekeeper.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .session import ClientBinding, SessionError

__all__ = [
    "E_AGENT_ALREADY_BOUND",
    "E_CLIENT_ALREADY_BOUND",
    "E_INVALID_BINDING",
    "E_UNKNOWN_AGENT",
    "ClientBindingError",
    "ClientBindingRegistry",
    "Player",
    "validate_client_bindings",
]

E_CLIENT_ALREADY_BOUND = "client_already_bound"
E_AGENT_ALREADY_BOUND = "agent_already_bound"
E_UNKNOWN_AGENT = "unknown_agent"
E_INVALID_BINDING = "invalid_binding"

_MAX_CLIENT_ID = 128
_MAX_AGENT_ID = 80


@dataclass(frozen=True)
class Player:
    """D59-D1: a human participant identity derived from one D58 client->agent binding.

    ``player_id`` is the bound ``client_id``; the player is bound to exactly one agent and is
    never an ``:Entity:Agent``. Possession uses the bound agent; human dialogue uses the player
    identity as the Event actor. A client with no binding is a spectator, not a Player.
    """

    player_id: str
    agent_id: str

    @property
    def client_id(self) -> str:
        return self.player_id


class ClientBindingError(SessionError):
    """Typed refusal for an invalid or conflicting client/agent binding (D58-D5)."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        client_id: str | None = None,
        agent_id: str | None = None,
    ) -> None:
        self.code = code
        self.client_id = client_id
        self.agent_id = agent_id
        super().__init__(message)


def _validate_ids(client_id: object, agent_id: object) -> tuple[str, str]:
    if not isinstance(client_id, str) or not client_id.strip() or len(client_id) > _MAX_CLIENT_ID:
        raise ClientBindingError(
            f"invalid client_id: {client_id!r}", code=E_INVALID_BINDING, client_id=str(client_id)
        )
    if not isinstance(agent_id, str) or not agent_id.strip() or len(agent_id) > _MAX_AGENT_ID:
        raise ClientBindingError(
            f"invalid agent_id: {agent_id!r}", code=E_INVALID_BINDING, agent_id=str(agent_id)
        )
    if client_id.strip() != client_id or agent_id.strip() != agent_id:
        raise ClientBindingError(
            "client_id and agent_id must not have surrounding whitespace",
            code=E_INVALID_BINDING,
            client_id=client_id,
            agent_id=agent_id,
        )
    return client_id, agent_id


class ClientBindingRegistry:
    """In-memory, one-client-per-agent / one-agent-per-client control registry."""

    def __init__(
        self,
        bindings: Iterable[ClientBinding] = (),
        *,
        known_agents: Iterable[str] | None = None,
    ) -> None:
        self._known_agents: frozenset[str] | None = (
            None if known_agents is None else frozenset(known_agents)
        )
        self._by_client: dict[str, str] = {}
        self._by_agent: dict[str, str] = {}
        for binding in bindings:
            self.bind_client(binding.client_id, binding.agent_id)

    def bind_client(self, client_id: str, agent_id: str) -> ClientBinding:
        """Bind ``client_id`` to ``agent_id``; same-pair re-bind is idempotent, conflicts refuse."""
        client_id, agent_id = _validate_ids(client_id, agent_id)
        if self._known_agents is not None and agent_id not in self._known_agents:
            raise ClientBindingError(
                f"unknown agent {agent_id!r} for client {client_id!r}",
                code=E_UNKNOWN_AGENT,
                client_id=client_id,
                agent_id=agent_id,
            )
        existing_agent = self._by_client.get(client_id)
        if existing_agent is not None:
            if existing_agent == agent_id:
                return ClientBinding(client_id=client_id, agent_id=agent_id)
            raise ClientBindingError(
                f"client {client_id!r} is already bound to agent {existing_agent!r}",
                code=E_CLIENT_ALREADY_BOUND,
                client_id=client_id,
                agent_id=agent_id,
            )
        existing_client = self._by_agent.get(agent_id)
        if existing_client is not None:
            raise ClientBindingError(
                f"agent {agent_id!r} is already controlled by client {existing_client!r}",
                code=E_AGENT_ALREADY_BOUND,
                client_id=client_id,
                agent_id=agent_id,
            )
        self._by_client[client_id] = agent_id
        self._by_agent[agent_id] = client_id
        return ClientBinding(client_id=client_id, agent_id=agent_id)

    def unbind(self, client_id: str) -> ClientBinding | None:
        """Remove ``client_id``'s binding (no-op returning ``None`` when it holds none)."""
        if not isinstance(client_id, str):
            raise ClientBindingError(
                f"invalid client_id: {client_id!r}",
                code=E_INVALID_BINDING,
                client_id=str(client_id),
            )
        agent_id = self._by_client.pop(client_id, None)
        if agent_id is None:
            return None
        if self._by_agent.get(agent_id) == client_id:
            del self._by_agent[agent_id]
        return ClientBinding(client_id=client_id, agent_id=agent_id)

    def binding_for_client(self, client_id: str) -> str | None:
        """The agent bound to ``client_id``, or ``None`` for a spectator/unbound client."""
        return self._by_client.get(client_id)

    def client_for_agent(self, agent_id: str) -> str | None:
        """The client controlling ``agent_id``, or ``None`` when unbound."""
        return self._by_agent.get(agent_id)

    def player_for_client(self, client_id: str) -> Player | None:
        """D59-D1: the Player record for a bound client, or ``None`` (spectator/unbound)."""
        agent_id = self._by_client.get(client_id)
        if agent_id is None:
            return None
        return Player(player_id=client_id, agent_id=agent_id)

    @property
    def players(self) -> tuple[Player, ...]:
        """Deterministic (player-sorted) view of all bound human players."""
        return tuple(
            Player(player_id=client_id, agent_id=self._by_client[client_id])
            for client_id in sorted(self._by_client)
        )

    @property
    def bindings(self) -> tuple[ClientBinding, ...]:
        """Deterministic (client-sorted) view of all active bindings."""
        return tuple(
            ClientBinding(client_id=client_id, agent_id=self._by_client[client_id])
            for client_id in sorted(self._by_client)
        )

    def __len__(self) -> int:
        return len(self._by_client)


def validate_client_bindings(
    bindings: Iterable[ClientBinding],
    *,
    known_agents: Iterable[str],
) -> tuple[ClientBinding, ...]:
    """Validate a bundle's recorded bindings (conflict/dangling check) without any reset."""
    registry = ClientBindingRegistry(known_agents=known_agents)
    ordered = sorted(bindings, key=lambda binding: (binding.client_id, binding.agent_id))
    for binding in ordered:
        registry.bind_client(binding.client_id, binding.agent_id)
    return tuple(ordered)
