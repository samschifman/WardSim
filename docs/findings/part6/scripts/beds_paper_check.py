# SPDX-License-Identifier: Apache-2.0
"""H120, the paper check: at a given occupancy, how often is no bed of the service free, by
arithmetic alone. Beds are taken at random moments and held as long as each patient needs, so the
number wanted is Poisson about its mean; a bed is wanted and not there when that is at or
over the beds there are. No simulation, and nothing about who would do better.

    uv run python docs/findings/part6/scripts/beds_paper_check.py
"""

import math

BEDS = {"medical wards (128 beds, as one)": 128, "surgical ward (44 beds)": 44,
        "intensive care (12 beds)": 12, "one medical ward by itself (32 beds)": 32}  # fmt: skip


def at_least(beds: int, mean: float) -> float:
    """The chance a Poisson number of this mean is at least so many."""
    term, below = math.exp(-mean), 0.0
    for k in range(beds):
        below += term
        term *= mean / (k + 1)
    return max(0.0, 1 - below)


print("| Beds | " + " | ".join(f"{o:.0%}" for o in (0.65, 0.70, 0.753, 0.80, 0.85, 0.90)) + " |")
print("|---|" + "---|" * 6)
for name, beds in BEDS.items():
    shares = [at_least(beds, o * beds) for o in (0.65, 0.70, 0.753, 0.80, 0.85, 0.90)]
    print(f"| {name} | " + " | ".join(f"{s:.1%}" for s in shares) + " |")
work = 10 * math.exp(0.8**2 / 2) / 60
print(f"\nOne placement is a mean of {work * 60:.0f} minutes of the coordinator's work; "
      f"30 a day are {30 * work:.1f} hours in 24, {30 * work / 24:.0%} of one person.")  # fmt: skip
