# SPDX-License-Identifier: Apache-2.0
"""Fit a lognormal (on length of stay + 0.5 days) to the NIS 2022 weighted LOS table.

Input: ``nis2022_los_distribution.csv`` — table C1, which is not committed; pass its path. It
was transcribed from the
HCUP NIS 2022 Core weighted summary statistics (``MaskedStats_NIS_2022_Core_Weighted.PDF``).
The fit is by least squares on the empirical CDF at integer day boundaries 0-10 and 30, 60.

Writes ``C1/nis2022_los_lognormal_fit.txt`` beneath the output directory. The fitted values are
the ones quoted in the register row ``los_distribution_shape``.
"""

from __future__ import annotations

import csv
import math
from statistics import NormalDist

from _common import output_dir, parser

BANDS = {"11-30": 30, "31-60": 60, "61-90": 90, "91-120": 120, "121-365": 365}


def main() -> None:
    args = parser(__doc__ or "", "path to nis2022_los_distribution.csv").parse_args()
    out = output_dir(args.out) / "C1"
    out.mkdir(parents=True, exist_ok=True)

    with open(args.input) as fh:
        rows = list(csv.DictReader(fh))
    pts: list[tuple[float, float]] = []
    cum = 0.0
    for r in rows:
        cum += float(r["pct"]) / 100
        hi = BANDS.get(r["los_days"])
        upper = int(r["los_days"]) if hi is None else hi
        if cum < 0.999:
            pts.append((upper + 0.5, cum))
    xs = [math.log(d) for d, _ in pts]
    zs = [NormalDist().inv_cdf(c) for _, c in pts]
    n = len(xs)
    mx, mz = sum(xs) / n, sum(zs) / n
    b = sum((z - mz) * (x - mx) for x, z in zip(xs, zs, strict=True)) / sum(
        (z - mz) ** 2 for z in zs
    )
    mu, sigma = mx - b * mz, b
    lines = [
        f"lognormal on (LOS+0.5): mu={mu:.4f} sigma={sigma:.4f}; "
        f"implied median={math.exp(mu) - 0.5:.2f} d, "
        f"mean={math.exp(mu + sigma**2 / 2) - 0.5:.2f} d"
    ]
    for d, c in pts:
        fitted = NormalDist().cdf((math.log(d) - mu) / sigma)
        lines.append(f"{d - 0.5} {round(c, 4)} {round(fitted, 4)}")
    text = "\n".join(lines) + "\n"
    (out / "nis2022_los_lognormal_fit.txt").write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
