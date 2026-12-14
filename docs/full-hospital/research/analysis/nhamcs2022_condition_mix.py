# SPDX-License-Identifier: Apache-2.0
"""Each journey condition's share of adult emergency visits, and its triage mix, NHAMCS 2022.

Input: ``ed2022-stata.dta`` (see ``nhamcs2022_ed.py``). Adults 18+, weighted by PATWT. Conditions
are by primary diagnosis (DIAG1, ICD-10-CM); "possible ACS" is chest pain (R07) with acute MI
(I21). "Background" is every adult visit that is none of the seven conditions, split by triage
level, with the share of each level admitted to the same hospital.

Small cells are flagged ``n<30`` and are indications only.

Writes ``G/nhamcs2022_condition_mix.csv`` beneath the output directory.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from _common import output_dir, parser

CONDITIONS = {
    "G1 hip fracture": ("S720", "S721", "S722"),
    "G3 chest pain or acute MI": ("R07", "I21"),
    "G4 sepsis": ("A40", "A41"),
    "G5 heart failure": ("I50",),
    "G6 COPD": ("J44",),
    "G7 pneumonia": ("J12", "J13", "J14", "J15", "J16", "J17", "J18"),
    "G8 appendicitis": ("K35", "K36", "K37"),
}


def main() -> None:
    args = parser(__doc__ or "", "path to ed2022-stata.dta").parse_args()
    out = output_dir(args.out) / "G"
    out.mkdir(parents=True, exist_ok=True)

    df = pd.read_stata(args.input, convert_categoricals=False)
    for c in ["AGE", "PATWT", "IMMEDR", "ADMITHOS"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df.AGE >= 18]
    total = df.PATWT.sum()
    dx = df.DIAG1.astype(str)

    def row(name: str, d: Any) -> list[Any]:
        triaged = d[d.IMMEDR.between(1, 5)]
        weight = triaged.PATWT.sum()
        levels = [
            round(100 * triaged.PATWT[triaged.IMMEDR == i].sum() / weight, 1) if weight else ""
            for i in range(1, 6)
        ]
        admitted = round(100 * d.PATWT[d.ADMITHOS == 1].sum() / d.PATWT.sum(), 1)
        flag = "n<30" if len(triaged) < 30 else ""
        return [
            name,
            len(d),
            round(100 * d.PATWT.sum() / total, 3),
            admitted,
            len(triaged),
            *levels,
            flag,
        ]

    rows: list[list[Any]] = []
    named = pd.Series(False, index=df.index)
    for name, codes in CONDITIONS.items():
        mask = pd.Series(False, index=df.index)
        for code in codes:
            mask |= dx.str[: len(code)] == code
        named |= mask
        rows.append(row(name, df[mask]))
    background = df[~named]
    rows.append(row("background (all other adult visits)", background))
    for level in range(1, 6):
        d = background[background.IMMEDR == level]
        triaged = background[background.IMMEDR.between(1, 5)]
        share = round(100 * d.PATWT.sum() / triaged.PATWT.sum(), 1)
        admitted = round(100 * d.PATWT[d.ADMITHOS == 1].sum() / d.PATWT.sum(), 1)
        rows.append(
            [
                f"background, triage level {level}",
                len(d),
                share,
                admitted,
                len(d),
                "",
                "",
                "",
                "",
                "",
                "",
            ]
        )
    frame = pd.DataFrame(
        rows,
        columns=[
            "group",
            "n_records",
            "pct_of_adult_visits_or_of_triaged_background",
            "pct_admitted",
            "n_triaged",
            "pct_level_1",
            "pct_level_2",
            "pct_level_3",
            "pct_level_4",
            "pct_level_5",
            "flag",
        ],
    )
    frame.to_csv(out / "nhamcs2022_condition_mix.csv", index=False)
    print(frame.to_string())


if __name__ == "__main__":
    main()
