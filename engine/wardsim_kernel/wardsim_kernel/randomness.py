# SPDX-License-Identifier: Apache-2.0
"""Randomness: one seed reproduces a run, and every draw has a name (ARCHITECTURE §5.2).

Two rules make runs comparable:

* **Streams are keyed by identity, not by order of creation.** The stream for patient P comes
  from the run seed and a stable key for P, so creating another patient changes nobody's luck.
* **Draws are named, not sequential.** There is no way to ask for "the next number". A draw is
  asked for by what it is *for* — this patient's clinical course, this patient's duration for
  this step — and the same name always gives the same value. A patient whose steps happen in a
  different order, because an agent acted or the hospital is laid out differently, still gets
  the same value for the same named draw.

This module is the only place in the engine allowed to create a random generator. Nothing uses
Python's ``random`` module or numpy's module-level functions; a test enforces it.
"""

from __future__ import annotations

import hashlib
import secrets
from typing import Any

import numpy as np

Key = str | int


class Randomness:
    """Hands out random generators by name. The same seed and name always give the same draws."""

    def __init__(self, seed: int) -> None:
        if seed < 0:
            raise ValueError("a seed is a non-negative integer")
        self.seed = seed

    @staticmethod
    def fresh_seed() -> int:
        """Draw a seed for a run that was not given one. The run records it. Below 2^53, so a
        browser holds it exactly and a seed copied from the viewer is the same seed (U21)."""
        return secrets.randbits(53)

    def named(self, *key: Key) -> np.random.Generator:
        """A generator for the draw named by ``key`` — for example
        ``("patient", "pop-a/door/41", "duration", "step-a")``.

        Each call returns a generator at the **start** of that name's stream, so asking twice
        gives the same values. Take from it everything the one named draw needs, then drop it.
        A sequence of draws is a sequence of names: put the index in the key.
        """
        if not key:
            raise ValueError("a draw needs a name")
        for part in key:
            if not isinstance(part, str | int) or isinstance(part, bool):
                raise TypeError(f"a key is made of strings and integers, not {type(part).__name__}")
        # A stable digest of the key, independent of Python's per-process string hashing.
        text = "\x1f".join(f"{type(part).__name__[0]}:{part}" for part in key)
        digest = hashlib.sha256(text.encode()).digest()
        words = [int.from_bytes(digest[i : i + 4], "big") for i in range(0, 16, 4)]
        return np.random.Generator(np.random.PCG64(np.random.SeedSequence([self.seed, *words])))

    # Small conveniences for the commonest single draws. Each is one named draw.

    def uniform(self, *key: Key) -> float:
        """One number in [0, 1) for the draw named by ``key``."""
        return float(self.named(*key).random())

    def choice(self, options: list[Any], weights: list[float], *key: Key) -> Any:
        """One of ``options``, with the given weights, for the draw named by ``key``."""
        if len(options) != len(weights) or not options:
            raise ValueError("options and weights must be the same non-zero length")
        total = float(sum(weights))
        if total <= 0:
            raise ValueError("weights must sum to more than zero")
        point = self.uniform(*key) * total
        running = 0.0
        for option, weight in zip(options, weights, strict=True):
            running += weight
            if point < running:
                return option
        return options[-1]
