"""Deterministic RNG streams."""

from __future__ import annotations

from socius_engine.simulation import derive_seed, make_rng, rand_key


def test_derive_seed_deterministic():
    assert derive_seed(42, 1, "kael") == derive_seed(42, 1, "kael")


def test_derive_seed_varies_by_component():
    assert derive_seed(42, 1, "kael") != derive_seed(42, 2, "kael")
    assert derive_seed(42, 1, "kael") != derive_seed(42, 1, "barris")
    assert derive_seed(42, 1, None) == derive_seed(42, 1, None)


def test_rand_key_deterministic():
    assert rand_key(7, "kael") == rand_key(7, "kael")
    assert rand_key(7, "kael") != rand_key(7, "marta")


def test_make_rng_reproducible():
    r1, r2 = make_rng(1337), make_rng(1337)
    assert [r1.random() for _ in range(5)] == [r2.random() for _ in range(5)]
