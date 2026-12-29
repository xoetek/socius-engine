"""SSoT invariants (INV-01..INV-20) and their consistency-check names (C1..C19).

Each invariant is asserted either in the writer transaction, in the retrieval predicate, or by a
``graph/cypher/checks`` query run after every turn in debug mode and always in acceptance tests
(A §1.4).
"""

from __future__ import annotations

from typing import NamedTuple

from .prompts_pl import MA_DLUG

__all__ = ["CHECKS", "CHECK_BY_INVARIANT", "INVARIANTS", "Invariant"]


class Invariant(NamedTuple):
    code: str
    description: str
    enforcement: str
    check: str | None = None


INVARIANTS: tuple[Invariant, ...] = (
    Invariant(
        "INV-01",
        "Referential integrity: every *_key resolves to an existing Entity",
        "writer resolves refs from the validated alias table before opening the tx",
        "C1",
    ),
    Invariant(
        "INV-02",
        "No orphan facts: every Fact is produced by an Event or is world_init",
        "objective Facts come from world_init or system templates that also write "
        "(:Event)-[:PRODUCED]->(:Fact); S1 has no fact-write template (assert_fact "
        "is refused with E_UNSUPPORTED_KIND)",
        "C2",
    ),
    Invariant(
        "INV-03",
        "No self-relationships, no duplicate open edges",
        "templates reject from == to; MERGE on endpoints + open-edge guard",
        "C3",
    ),
    Invariant(
        "INV-04",
        "Monotonic tick cursor: the L5 tick seal never moves the world tick backwards; "
        "C4 ensures no entity tick is ahead of the world tick",
        "L5_seal_tick guard WHERE w.tick <= $tick (a lagging seal is a no-op); "
        "C4 checks created_tick/updated_tick <= world tick",
        "C4",
    ),
    Invariant(
        "INV-05",
        "One open LOCATED_IN per agent; alive agents are either at exactly one location or in "
        "transit (moving_to + arrival_tick set, no open LOCATED_IN); non-alive agents have none",
        "T18 departure closes LOCATED_IN and sets journey props; T19 arrival opens LOCATED_IN and "
        "clears them under the Agent version guard; C05 count guard",
        "C5",
    ),
    Invariant(
        "INV-06",
        "Whitelist predicates only",
        "ValidatedTurn rejects unknown predicates before any DB call",
        "C6",
    ),
    Invariant(
        "INV-07",
        "No direct LLM writes (WF_01)",
        "only graph/writer.py holds the socius_rw write connection on the product turn path; "
        "retrieval uses socius_ro; admin (neo4j_user) is reserved for "
        "migrations/seeding/maintenance",
        None,
    ),
    Invariant(
        "INV-08",
        "Facts append-only; statement/confidence never rewritten",
        "writer has no update path; supersession/retraction only",
        None,
    ),
    Invariant(
        "INV-09",
        "Knowledge temporally sound: learned_tick <= tick",
        "template stamps learned_tick; retrieval filters it",
        "C11",
    ),
    Invariant(
        "INV-10",
        "Task.assignee_key equals the open ASSIGNED_TO agent",
        "both updated in one template",
        "C8",
    ),
    Invariant(
        "INV-11",
        f"Projection bijection: open {MA_DLUG} edge iff active debt Fact",
        "Fact and edge written in the same tx",
        "C9",
    ),
    Invariant(
        "INV-12",
        "No overlapping validity for functional predicates",
        "append closes the previous active Fact before opening the new one",
        "C10",
    ),
    Invariant(
        "INV-13",
        "No visibility leakage: every rendered node is covered",
        "retrieval predicate; serializer never expands beyond the slice",
        "C12",
    ),
    Invariant(
        "INV-14",
        "Belief integrity: KNOWS_ABOUT/PERCEIVED refs exist and are temporally sound",
        "writer resolves targets and stamps the tick",
        "C13",
    ),
    Invariant(
        "INV-15",
        "Every contradicting claim has a Contradiction node in the same tx",
        "checked by C14; no current write template emits claim Facts (D35 removed "
        "assert_fact); a future claim producer must create the Contradiction in the "
        "same transaction",
        "C14",
    ),
    Invariant(
        "INV-16",
        "Name claims (CALLS) have an Agent observer and an Agent or Player target, one active "
        "claim per (observer,target), learned_tick <= world tick and evidence_event_id "
        "resolving to an Event",
        "T25_introduce writes CALLS per speech observer (listener + witnesses) for an Agent "
        "speaker and T27_player_introduce for a Player speaker (D94-D2); C15 checks endpoints "
        "(observer Agent, target Agent or Player), uniqueness, temporal soundness and "
        "evidence existence",
        "C15",
    ),
    Invariant(
        "INV-17",
        "Agent lifecycle props: birth_tick <= world tick and gender in the closed female/male set",
        "seed/worldgen validation stamps gender and birth_tick on every Agent; C16 checks that "
        "every Agent carries both props with birth_tick <= world tick and a valid gender",
        "C16",
    ),
    Invariant(
        "INV-18",
        "Agent death state: every dead Agent has died_tick within [birth_tick, world tick] and no "
        "open LOCATED_IN or journey props; every alive Agent has died_tick NULL",
        "D98-D4: T28_death sets status='dead' and died_tick, closes LOCATED_IN and clears the "
        "five journey props in one transaction; C17 checks the committed death state (D98-D7)",
        "C17",
    ),
    Invariant(
        "INV-19",
        "No open (open/in_progress/blocked) task has an open ASSIGNED_TO edge to a dead Agent",
        "D98-D4: T28_death closes the dead agent's open ASSIGNED_TO edges and reassigns the task "
        "to a co-located living adult or marks it failed in the same transaction; C18 checks "
        "the committed state (D98-D7)",
        "C18",
    ),
    Invariant(
        "INV-20",
        "Partnership relation: every PARTNER edge is symmetric with matching since_tick <= world "
        "tick, endpoints are Entity:Agent, and each living Agent has at most one PARTNER edge to "
        "another living Agent (dead partners kept as memory do not block)",
        "D99-D2/D3/D5: T29_partner writes both directed PARTNER edges with since_tick in one "
        "transaction after eligibility checks; T30_propose_partnership and "
        "T31_decline_partnership write only the courtship/decline Events; C19 checks the "
        "committed relation",
        "C19",
    ),
)

CHECK_BY_INVARIANT: dict[str, str] = {inv.code: inv.check for inv in INVARIANTS if inv.check}

# Consistency check names, in canonical order (A §1.4).
CHECKS: tuple[str, ...] = tuple(f"C{i}" for i in range(1, 20))
