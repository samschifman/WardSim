# SPDX-License-Identifier: Apache-2.0
"""Terminology lookup helper — find and verify clinical codes.

Supports SNOMED CT, LOINC, RxNorm, ICD-10-CM, and CVX per the guide's
``docs/fhir-ig/input/pagecontent/terminology.md``.
Never raises — all errors are mapped to a ``status`` field in the result.
"""

from __future__ import annotations

import importlib.resources
import os
from dataclasses import asdict, dataclass, field
from typing import Any

import httpx

TX_SERVER = os.environ.get("WARDSIM_TX_URL", "https://tx.fhir.org/r4")

SYSTEM_URIS: dict[str, str] = {
    "snomed": "http://snomed.info/sct",
    "loinc": "http://loinc.org",
    "rxnorm": "http://www.nlm.nih.gov/research/umls/rxnorm",
    "icd10cm": "http://hl7.org/fhir/sid/icd-10-cm",
    "cvx": "http://hl7.org/fhir/sid/cvx",
}

FHIR_HEADERS = {
    "Accept": "application/fhir+json",
    "Content-Type": "application/fhir+json",
}

_SUPPORTED_SYSTEMS = frozenset(SYSTEM_URIS.keys())


@dataclass
class CodeMatch:
    code: str
    display: str


@dataclass
class FindResult:
    status: str
    system: str
    matches: list[CodeMatch] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerifyResult:
    status: str
    system: str
    code: str
    display: str = ""
    active: bool | None = None
    matches_hint: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _token_overlap(text1: str, text2: str) -> int:
    t1 = {w.lower() for w in text1.split()}
    t2 = {w.lower() for w in text2.split()}
    return len(t1 & t2)


def _matches_hint(display: str, hint: str) -> bool:
    if not hint:
        return True
    return _token_overlap(display, hint) > 0


def find(system: str, text: str, limit: int = 5, timeout: float = 30.0) -> FindResult:
    """Search for codes matching free-text. Never raises."""
    system = system.lower()
    if system not in _SUPPORTED_SYSTEMS:
        return FindResult(status="unsupported-system", system=system)

    uri = SYSTEM_URIS[system]
    try:
        if system == "snomed":
            return _find_snomed(text, limit, timeout)
        elif system == "loinc":
            return _find_loinc(text, limit, timeout)
        elif system == "icd10cm":
            return _find_icd10cm(text, limit, timeout)
        elif system == "rxnorm":
            return _find_rxnorm(text, limit, timeout)
        elif system == "cvx":
            return _find_cvx(text, limit)
    except (httpx.HTTPError, httpx.TimeoutException, OSError):
        return FindResult(status="network-error", system=uri)

    return FindResult(status="unsupported-system", system=uri)


def verify(system: str, code: str, hint: str | None = None, timeout: float = 30.0) -> VerifyResult:
    """Verify a code exists and is active. Never raises."""
    system = system.lower()
    if system not in _SUPPORTED_SYSTEMS:
        return VerifyResult(status="unsupported-system", system=system, code=code)

    uri = SYSTEM_URIS[system]
    try:
        if system == "snomed":
            return _verify_snomed(code, hint, timeout)
        elif system == "loinc":
            return _verify_loinc(code, hint, timeout)
        elif system == "icd10cm":
            return _verify_icd10cm(code, hint, timeout)
        elif system == "rxnorm":
            return _verify_rxnorm(code, hint, timeout)
        elif system == "cvx":
            return _verify_cvx(code, hint)
    except (httpx.HTTPError, httpx.TimeoutException, OSError):
        return VerifyResult(status="network-error", system=uri, code=code)

    return VerifyResult(status="unsupported-system", system=uri, code=code)


# ---------------------------------------------------------------------------
# SNOMED CT via tx.fhir.org
# ---------------------------------------------------------------------------


def _find_snomed(text: str, limit: int, timeout: float) -> FindResult:
    uri = SYSTEM_URIS["snomed"]
    body = {
        "resourceType": "Parameters",
        "parameter": [
            {"name": "url", "valueUri": "http://snomed.info/sct?fhir_vs"},
            {"name": "filter", "valueString": text},
            {"name": "count", "valueInteger": 40},
            {"name": "activeOnly", "valueBoolean": True},
        ],
    }
    resp = httpx.post(
        f"{TX_SERVER}/ValueSet/$expand", json=body, headers=FHIR_HEADERS, timeout=timeout
    )
    resp.raise_for_status()
    data = resp.json()

    contains = data.get("expansion", {}).get("contains", [])
    query_tokens = {w.lower() for w in text.split()}
    filtered = []
    for item in contains:
        display = item.get("display", "")
        display_tokens = {w.lower() for w in display.split()}
        overlap = len(query_tokens & display_tokens)
        if overlap > 0:
            filtered.append((overlap, len(display), item))

    filtered.sort(key=lambda x: (-x[0], x[1]))
    matches = [
        CodeMatch(code=item["code"], display=item.get("display", ""))
        for _, _, item in filtered[:limit]
    ]
    return FindResult(
        status="ok" if matches else "not-found",
        system=uri,
        matches=matches,
    )


def _verify_snomed(code: str, hint: str | None, timeout: float) -> VerifyResult:
    uri = SYSTEM_URIS["snomed"]
    resp = httpx.get(
        f"{TX_SERVER}/CodeSystem/$lookup",
        params={
            "system": uri,
            "code": code,
            "property": "inactive",
        },
        headers={"Accept": "application/fhir+json"},
        timeout=timeout,
    )
    if resp.status_code in (404, 400):
        return VerifyResult(status="not-found", system=uri, code=code)
    resp.raise_for_status()
    data = resp.json()

    display = ""
    inactive = False
    for param in data.get("parameter", []):
        if param.get("name") == "display":
            display = param.get("valueString", "")
        if param.get("name") == "property":
            parts = param.get("part", [])
            prop_code = None
            prop_val = None
            for p in parts:
                if p.get("name") == "code":
                    prop_code = p.get("valueCode")
                if p.get("name") == "value":
                    prop_val = p.get("valueBoolean", False)
            if prop_code == "inactive":
                inactive = bool(prop_val)

    return VerifyResult(
        status="ok",
        system=uri,
        code=code,
        display=display,
        active=not inactive,
        matches_hint=_matches_hint(display, hint or ""),
    )


# ---------------------------------------------------------------------------
# LOINC via NLM Clinical Tables
# ---------------------------------------------------------------------------

_LOINC_URL = "https://clinicaltables.nlm.nih.gov/api/loinc_items/v3/search"


def _find_loinc(text: str, limit: int, timeout: float) -> FindResult:
    uri = SYSTEM_URIS["loinc"]
    resp = httpx.get(_LOINC_URL, params={"terms": text, "maxList": limit}, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()

    codes = data[1] if len(data) > 1 else []
    displays_raw = data[3] if len(data) > 3 else []
    matches = []
    for i, code in enumerate(codes):
        display = displays_raw[i][0] if i < len(displays_raw) and displays_raw[i] else code
        matches.append(CodeMatch(code=code, display=display))

    return FindResult(
        status="ok" if matches else "not-found",
        system=uri,
        matches=matches[:limit],
    )


def _verify_loinc(code: str, hint: str | None, timeout: float) -> VerifyResult:
    uri = SYSTEM_URIS["loinc"]
    resp = httpx.get(_LOINC_URL, params={"terms": code, "maxList": 5}, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()

    codes = data[1] if len(data) > 1 else []
    displays_raw = data[3] if len(data) > 3 else []
    for i, c in enumerate(codes):
        if c == code:
            display = displays_raw[i][0] if i < len(displays_raw) and displays_raw[i] else code
            return VerifyResult(
                status="ok",
                system=uri,
                code=code,
                display=display,
                active=True,
                matches_hint=_matches_hint(display, hint or ""),
            )

    return VerifyResult(status="not-found", system=uri, code=code)


# ---------------------------------------------------------------------------
# ICD-10-CM via NLM Clinical Tables
# ---------------------------------------------------------------------------

_ICD10CM_URL = "https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search"


def _find_icd10cm(text: str, limit: int, timeout: float) -> FindResult:
    uri = SYSTEM_URIS["icd10cm"]
    resp = httpx.get(
        _ICD10CM_URL,
        params={"sf": "code,name", "terms": text, "maxList": limit},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()

    codes = data[1] if len(data) > 1 else []
    displays_raw = data[3] if len(data) > 3 else []
    matches = []
    for i, code in enumerate(codes):
        if i < len(displays_raw) and len(displays_raw[i]) > 1:
            display = displays_raw[i][1]
        elif i < len(displays_raw) and displays_raw[i]:
            display = displays_raw[i][0]
        else:
            display = code
        matches.append(CodeMatch(code=code, display=display))

    return FindResult(
        status="ok" if matches else "not-found",
        system=uri,
        matches=matches[:limit],
    )


def _verify_icd10cm(code: str, hint: str | None, timeout: float) -> VerifyResult:
    uri = SYSTEM_URIS["icd10cm"]
    resp = httpx.get(
        _ICD10CM_URL,
        params={"sf": "code,name", "terms": code, "maxList": 5},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()

    codes = data[1] if len(data) > 1 else []
    displays_raw = data[3] if len(data) > 3 else []
    for i, c in enumerate(codes):
        if c == code:
            if i < len(displays_raw) and len(displays_raw[i]) > 1:
                display = displays_raw[i][1]
            elif i < len(displays_raw) and displays_raw[i]:
                display = displays_raw[i][0]
            else:
                display = code
            return VerifyResult(
                status="ok",
                system=uri,
                code=code,
                display=display,
                active=True,
                matches_hint=_matches_hint(display, hint or ""),
            )

    return VerifyResult(status="not-found", system=uri, code=code)


# ---------------------------------------------------------------------------
# RxNorm via RxNav (NLM)
# ---------------------------------------------------------------------------

_RXNAV_BASE = "https://rxnav.nlm.nih.gov/REST"


def _find_rxnorm(text: str, limit: int, timeout: float) -> FindResult:
    uri = SYSTEM_URIS["rxnorm"]
    resp = httpx.get(
        f"{_RXNAV_BASE}/rxcui.json",
        params={"name": text, "search": "2"},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()

    rxcuis = data.get("idGroup", {}).get("rxnormId", [])
    if not rxcuis:
        resp2 = httpx.get(
            f"{_RXNAV_BASE}/approximateTerm.json",
            params={"term": text, "maxEntries": str(limit)},
            timeout=timeout,
        )
        resp2.raise_for_status()
        data2 = resp2.json()
        candidates = data2.get("approximateGroup", {}).get("candidate", [])
        rxcuis = [c["rxcui"] for c in candidates if "rxcui" in c][:limit]

    matches = []
    for rxcui in rxcuis[:limit]:
        display = _rxnorm_display(rxcui, timeout)
        matches.append(CodeMatch(code=rxcui, display=display))

    return FindResult(
        status="ok" if matches else "not-found",
        system=uri,
        matches=matches,
    )


def _rxnorm_display(rxcui: str, timeout: float) -> str:
    resp = httpx.get(
        f"{_RXNAV_BASE}/rxcui/{rxcui}/property.json",
        params={"propName": "RxNorm Name"},
        timeout=timeout,
    )
    if resp.status_code != 200:
        return rxcui
    data = resp.json()
    concepts = data.get("propConceptGroup", {}).get("propConcept", [])
    if concepts:
        return str(concepts[0].get("propValue", rxcui))
    return rxcui


def _verify_rxnorm(code: str, hint: str | None, timeout: float) -> VerifyResult:
    uri = SYSTEM_URIS["rxnorm"]
    display = _rxnorm_display(code, timeout)
    if display == code:
        return VerifyResult(status="not-found", system=uri, code=code)
    return VerifyResult(
        status="ok",
        system=uri,
        code=code,
        display=display,
        active=True,
        matches_hint=_matches_hint(display, hint or ""),
    )


# ---------------------------------------------------------------------------
# CVX — offline file
# ---------------------------------------------------------------------------

_CVX_DATA: list[tuple[str, str, str, str]] | None = None


def _load_cvx() -> list[tuple[str, str, str, str]]:
    global _CVX_DATA
    if _CVX_DATA is not None:
        return _CVX_DATA

    try:
        ref = importlib.resources.files("wardsim_fhir") / "data" / "cvx.txt"
        text = ref.read_text(encoding="utf-8")
    except (FileNotFoundError, TypeError):
        _CVX_DATA = []
        return _CVX_DATA

    rows: list[tuple[str, str, str, str]] = []
    for line in text.strip().splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 5:
            code, short, full, _notes, status = parts[0], parts[1], parts[2], parts[3], parts[4]
            rows.append((code, short, full, status))
    _CVX_DATA = rows
    return _CVX_DATA


def _find_cvx(text: str, limit: int) -> FindResult:
    uri = SYSTEM_URIS["cvx"]
    rows = _load_cvx()
    if not rows:
        return FindResult(status="not-found", system=uri)

    query_tokens = {w.lower() for w in text.split()}
    scored: list[tuple[int, int, str, str]] = []
    for code, short, full, status in rows:
        short_tokens = {w.lower() for w in short.split()}
        full_tokens = {w.lower() for w in full.split()}
        short_overlap = len(query_tokens & short_tokens)
        full_overlap = len(query_tokens & full_tokens)
        best_overlap = max(short_overlap, full_overlap)
        if best_overlap == 0:
            continue
        active_bonus = 1 if status.lower() == "active" else 0
        short_bonus = 1 if short_overlap > 0 else 0
        scored.append(
            (-(best_overlap * 10 + active_bonus * 5 + short_bonus * 2), len(short), code, short)
        )

    scored.sort()
    matches = [CodeMatch(code=c, display=d) for _, _, c, d in scored[:limit]]
    return FindResult(
        status="ok" if matches else "not-found",
        system=uri,
        matches=matches,
    )


def _verify_cvx(code: str, hint: str | None) -> VerifyResult:
    uri = SYSTEM_URIS["cvx"]
    rows = _load_cvx()
    for c, short, _full, status in rows:
        if c == code:
            return VerifyResult(
                status="ok",
                system=uri,
                code=code,
                display=short,
                active=status.lower() == "active",
                matches_hint=_matches_hint(short, hint or ""),
            )
    return VerifyResult(status="not-found", system=uri, code=code)
