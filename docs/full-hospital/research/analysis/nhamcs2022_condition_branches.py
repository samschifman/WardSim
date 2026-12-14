# SPDX-License-Identifier: Apache-2.0
"""Emergency-department disposition branches by primary diagnosis, NHAMCS 2022.

Input: ``ed2022-stata.dta`` (see ``nhamcs2022_ed.py``). Primary diagnosis is DIAG1 (ICD-10-CM,
first three or four characters). Adults 18+, weighted by PATWT, standard errors by Taylor
linearisation (CSTRATM/CPSUM). ADMIT codes per ``doc22-ed-508.pdf``: 1 critical care,
2 stepdown, 3 OR, 4 mental health, 5 cath lab, 6 other bed.

Writes ``G/nhamcs2022_ed_branches_by_condition.csv`` beneath the output directory.
"""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
from _common import output_dir, parser

NAN = float("nan")


def prop(y: Any, d: Any) -> tuple[Any, float]:
    """Weighted percentage of ``y`` within ``d``, with its linearised standard error."""
    w = d.PATWT.values
    yy = y.astype(float).values
    p = (w * yy).sum() / w.sum()
    z = w * (yy - p) / w.sum()
    t = (
        pd.DataFrame({"h": d.CSTRATM.values, "c": d.CPSUM.values, "z": z})
        .groupby(["h", "c"])
        .z.sum()
        .reset_index()
    )
    v = sum(
        len(g) / (len(g) - 1) * ((g.z - g.z.mean()) ** 2).sum()
        for _, g in t.groupby("h")
        if len(g) > 1
    )
    return 100 * p, 100 * math.sqrt(v)


def main() -> None:
    args = parser(__doc__ or "", "path to ed2022-stata.dta").parse_args()
    out = output_dir(args.out) / "G"
    out.mkdir(parents=True, exist_ok=True)

    df = pd.read_stata(args.input, convert_categoricals=False)
    for c in ["AGE", "ADMITHOS", "ADMIT", "TRANOTH", "PATWT", "CSTRATM", "CPSUM", "LOV"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df.AGE >= 18]
    dx = df.DIAG1.astype(str)
    cond = {
        "G1 hip fracture (S72.0-S72.2)": dx.str[:4].isin(["S720", "S721", "S722"]),
        "G3 chest pain (R07)": dx.str[:3] == "R07",
        "G3 acute MI (I21)": dx.str[:3] == "I21",
        "G4 sepsis (A40-A41)": dx.str[:3].isin(["A40", "A41"]),
        "G5 heart failure (I50)": dx.str[:3] == "I50",
        "G6 COPD (J44)": dx.str[:3] == "J44",
        "G7 pneumonia (J12-J18)": dx.str[:3].isin(
            ["J12", "J13", "J14", "J15", "J16", "J17", "J18"]
        ),
        "G8 appendicitis (K35-K37)": dx.str[:3].isin(["K35", "K36", "K37"]),
    }
    rows: list[list[Any]] = []
    for name, m in cond.items():
        d = df[m]
        n = len(d)
        adm = d.ADMITHOS == 1
        pa, sa = prop(adm, d) if n else (NAN, NAN)
        pt, st = prop(d.TRANOTH == 1, d) if n else (NAN, NAN)
        da = d[adm & d.ADMIT.isin([1, 2, 3, 4, 5, 6])]
        picu, sicu = prop(da.ADMIT == 1, da) if len(da) > 1 else (NAN, NAN)
        rows.append(
            [
                name,
                n,
                round(d.PATWT.sum()),
                round(pa, 1),
                round(sa, 1),
                round(pt, 1),
                round(st, 1),
                len(da),
                round(picu, 1),
                round(sicu, 1),
                "unreliable (n<30)" if n < 30 else "",
            ]
        )
    frame = pd.DataFrame(
        rows,
        columns=[
            "condition",
            "n_records",
            "weighted_visits",
            "pct_admitted",
            "se",
            "pct_transferred_out",
            "se_t",
            "n_admitted_with_unit",
            "pct_of_admitted_to_critical_care",
            "se_icu",
            "flag",
        ],
    )
    frame.to_csv(out / "nhamcs2022_ed_branches_by_condition.csv", index=False)
    print(frame.to_string())


if __name__ == "__main__":
    main()
