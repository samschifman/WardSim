# SPDX-License-Identifier: Apache-2.0
"""Derive emergency-department parameters from the NHAMCS 2022 ED public-use file.

Input: ``ed2022-stata.dta`` from
https://ftp.cdc.gov/pub/Health_Statistics/NCHS/dataset_documentation/NHAMCS/stata/ed2022-stata.zip
Variable meanings are from ``doc22-ed-508.pdf`` (ARRTIME, VDAYR, VMONTH, IMMEDR, LOV, ADMITHOS,
TRANOTH, TRANPSYC, LWBS, LBTC, LEFTAMA, BOARDED, PATWT, CSTRATM, CPSUM).

Method: weighted estimates with PATWT; standard errors by Taylor linearisation with a
with-replacement ultimate-cluster design (strata CSTRATM, PSU CPSUM), as the documentation
recommends. Quantiles are weighted (no SE). Population: adults 18+.

Writes tables B1-B6 beneath the output directory. Usage, from the repository root::

    uv run --group research python docs/full-hospital/research/analysis/nhamcs2022_ed.py \\
        <path to ed2022-stata.dta>
"""

from __future__ import annotations

import math
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np
import pandas as pd
from _common import output_dir, parser

NUMERIC_COLUMNS = [
    "AGE",
    "ARRTIME",
    "VDAYR",
    "VMONTH",
    "IMMEDR",
    "LOV",
    "ADMITHOS",
    "TRANOTH",
    "TRANPSYC",
    "LWBS",
    "LBTC",
    "LEFTAMA",
    "BOARDED",
    "PATWT",
    "CSTRATM",
    "CPSUM",
    "OBSDIS",
    "OBSHOS",
    "DIEDED",
    "DOA",
]

NOTE = (
    "NHAMCS 2022 ED public-use file; adults 18+; weighted with PATWT; "
    "SE by Taylor linearisation (CSTRATM/CPSUM)."
)

QUANTILES = [0.10, 0.25, 0.50, 0.75, 0.90]


def normal_ppf(qs: list[float]) -> Any:
    """Inverse standard-normal CDF at each of ``qs``."""
    return np.array([NormalDist().inv_cdf(x) for x in qs])


def prop_se(df: Any, y: Any, mask: Any = None) -> tuple[Any, float]:
    """Weighted proportion of ``y`` (0/1) within ``mask``, with its linearised standard error."""
    d = df if mask is None else df[mask]
    w = d.PATWT.values
    yy = y[d.index].astype(float) if isinstance(y, pd.Series) else y
    p = (w * yy).sum() / w.sum()
    z = w * (yy - p) / w.sum()
    t = (
        pd.DataFrame({"h": d.CSTRATM.values, "c": d.CPSUM.values, "z": z})
        .groupby(["h", "c"])
        .z.sum()
        .reset_index()
    )
    var = 0.0
    for _, g in t.groupby("h"):
        n = len(g)
        if n > 1:
            var += n / (n - 1) * ((g.z - g.z.mean()) ** 2).sum()
    return p, math.sqrt(var)


def wquant(x: Any, w: Any, qs: list[float]) -> list[float]:
    """Weighted quantiles of ``x``."""
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return [float(np.interp(q, c, x)) for q in qs]


def lognorm_fit(qs: list[float], vals: list[float]) -> tuple[Any, Any]:
    """Fit a lognormal through quantiles; returns ``(mu, sigma)``."""
    zq = normal_ppf(qs)
    lv = np.log(vals)
    s, m = np.polyfit(zq, lv, 1)
    return m, s


def pct(pair: tuple[Any, float]) -> list[Any]:
    """A (proportion, se) pair as percentages rounded to two places."""
    return [round(100 * x, 2) for x in pair]


def main() -> None:
    args = parser(__doc__ or "", "path to ed2022-stata.dta").parse_args()
    out = output_dir(args.out)

    def save(rel: str, frame: Any) -> None:
        path = Path(out) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(path, index=False)
        print("wrote", rel)

    df = pd.read_stata(args.input, convert_categoricals=False)
    for c in NUMERIC_COLUMNS:
        # Some fields (e.g. ARRTIME) are stored as text.
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df.AGE >= 18].copy()
    weights = df.PATWT.values
    print("adult records", len(df), "weighted", round(weights.sum()))

    # Arrivals by hour.
    rows: list[list[Any]] = []
    hr = (df.ARRTIME // 100).where(df.ARRTIME >= 0)
    for h in range(24):
        p, se = prop_se(df, (hr == h).astype(int), df.ARRTIME >= 0)
        rows.append([h, round(100 * p, 2), round(100 * se, 2)])
    save(
        "B1/arrivals_by_hour.csv",
        pd.DataFrame(rows, columns=["hour", "pct_of_arrivals", "se_pct"]),
    )
    print("arrival time missing (unweighted n):", (df.ARRTIME < 0).sum())

    # Weekday and month.
    names = {1: "Sun", 2: "Mon", 3: "Tue", 4: "Wed", 5: "Thu", 6: "Fri", 7: "Sat"}
    rows = [[k, names[k], *pct(prop_se(df, (df.VDAYR == k).astype(int)))] for k in range(1, 8)]
    save(
        "B1/arrivals_by_weekday.csv",
        pd.DataFrame(rows, columns=["vdayr", "day", "pct_of_visits", "se_pct"]),
    )
    rows = [[m, *pct(prop_se(df, (df.VMONTH == m).astype(int)))] for m in range(1, 13)]
    save(
        "B1/visits_by_month.csv",
        pd.DataFrame(rows, columns=["month", "pct_of_visits", "se_pct"]),
    )

    # Triage.
    lab = {
        1: "1 Immediate",
        2: "2 Emergent",
        3: "3 Urgent",
        4: "4 Semi-urgent",
        5: "5 Nonurgent",
    }
    tri = df.IMMEDR.between(1, 5)
    rows = []
    for k in range(1, 6):
        p, se = prop_se(df, (df.IMMEDR == k).astype(int), tri)
        pa, _sea = prop_se(df, (df.IMMEDR == k).astype(int))
        rows.append([lab[k], round(100 * p, 2), round(100 * se, 2), round(100 * pa, 2)])
    for code, nm in [
        (0, "0 no triage"),
        (7, "7 ESA does not triage"),
        (-8, "-8 unknown"),
        (-9, "-9 blank"),
    ]:
        pa, _ = prop_se(df, (df.IMMEDR == code).astype(int))
        rows.append([nm, "", "", round(100 * pa, 2)])
    save(
        "B2/triage_level_shares.csv",
        pd.DataFrame(rows, columns=["level", "pct_of_triaged_1to5", "se_pct", "pct_of_all_visits"]),
    )

    # Dispositions and length of stay.
    left = (df.LWBS == 1) | (df.LBTC == 1) | (df.LEFTAMA == 1)
    xfer = (df.TRANOTH == 1) | (df.TRANPSYC == 1)
    died = (df.DIEDED == 1) | (df.DOA == 1)
    adm = df.ADMITHOS == 1
    dis = ~adm & ~xfer & ~left & ~died & (df.OBSDIS == 0) & (df.OBSHOS == 0)
    rows = []
    for nm, m in [
        ("discharged home (not admitted, transferred, left, died or observation)", dis),
        ("admitted to this hospital", adm),
        ("all adult visits", pd.Series(True, index=df.index)),
    ]:
        d = df[m & (df.LOV > 0)]
        q = wquant(d.LOV.values.astype(float), d.PATWT.values, QUANTILES)
        mu, s = lognorm_fit(QUANTILES, q)
        rows.append([nm, len(d), *[round(x, 1) for x in q], round(mu, 4), round(s, 4)])
    save(
        "B3/ed_los_by_disposition.csv",
        pd.DataFrame(
            rows,
            columns=[
                "group",
                "n_records",
                "p10_min",
                "p25_min",
                "p50_min",
                "p75_min",
                "p90_min",
                "lognormal_mu",
                "lognormal_sigma",
            ],
        ),
    )

    # Admission rate.
    rows = [["all adult visits", *pct(prop_se(df, adm.astype(int)))]]
    for k in range(1, 6):
        rows.append([lab[k], *pct(prop_se(df, adm.astype(int), df.IMMEDR == k))])
    save(
        "B4/ed_admission_rate.csv",
        pd.DataFrame(rows, columns=["group", "pct_admitted_this_hospital", "se_pct"]),
    )

    # Boarding.
    d = df[adm & (df.BOARDED >= 0)]
    q = wquant(d.BOARDED.values.astype(float), d.PATWT.values, QUANTILES)
    pos = d[d.BOARDED > 0]
    mu, s = lognorm_fit(
        QUANTILES, wquant(pos.BOARDED.values.astype(float), pos.PATWT.values, QUANTILES)
    )
    save(
        "B5/boarding_time.csv",
        pd.DataFrame(
            [
                [
                    len(d),
                    round(100 * (d.PATWT[d.BOARDED == 0].sum() / d.PATWT.sum()), 2),
                    *[round(x, 1) for x in q],
                    round(mu, 4),
                    round(s, 4),
                ]
            ],
            columns=[
                "n_records",
                "pct_zero_minutes",
                "p10_min",
                "p25_min",
                "p50_min",
                "p75_min",
                "p90_min",
                "lognormal_mu_positive",
                "lognormal_sigma_positive",
            ],
        ),
    )
    print(
        "admitted with BOARDED missing/NA (unweighted):",
        (adm & (df.BOARDED < 0)).sum(),
        "of",
        adm.sum(),
    )

    # Leaving before being seen.
    rows = [
        [nm, *pct(prop_se(df, m.astype(int)))]
        for nm, m in [
            ("LWBS", df.LWBS == 1),
            ("LBTC", df.LBTC == 1),
            ("LEFTAMA", df.LEFTAMA == 1),
            ("LWBS or LBTC", (df.LWBS == 1) | (df.LBTC == 1)),
        ]
    ]
    save("B6/lwbs_rate.csv", pd.DataFrame(rows, columns=["measure", "pct_of_visits", "se_pct"]))
    print(NOTE)


if __name__ == "__main__":
    main()
