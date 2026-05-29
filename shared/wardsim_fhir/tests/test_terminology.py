# SPDX-License-Identifier: Apache-2.0
"""Tests for terminology_lookup helper with mocked HTTP."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
from wardsim_fhir.terminology import (
    CodeMatch,
    FindResult,
    VerifyResult,
    _matches_hint,
    _token_overlap,
    find,
    verify,
)


class TestTokenOverlap:
    def test_full_overlap(self) -> None:
        assert _token_overlap("knee joint", "knee joint") == 2

    def test_partial_overlap(self) -> None:
        assert _token_overlap("knee osteoarthritis", "knee joint") == 1

    def test_no_overlap(self) -> None:
        assert _token_overlap("heart rate", "knee joint") == 0

    def test_case_insensitive(self) -> None:
        assert _token_overlap("Knee Joint", "knee JOINT") == 2


class TestMatchesHint:
    def test_empty_hint_always_true(self) -> None:
        assert _matches_hint("anything", "") is True

    def test_matching_hint(self) -> None:
        assert _matches_hint("Osteoarthritis of knee", "knee") is True

    def test_non_matching_hint(self) -> None:
        assert _matches_hint("Heart rate", "knee") is False


class TestUnsupportedSystem:
    def test_find_unsupported(self) -> None:
        result = find("unknown_system", "test")
        assert result.status == "unsupported-system"

    def test_verify_unsupported(self) -> None:
        result = verify("unknown_system", "12345")
        assert result.status == "unsupported-system"


class TestNetworkError:
    @patch("wardsim_fhir.terminology.httpx.post", side_effect=httpx.ConnectError("fail"))
    def test_find_network_error(self, _mock: MagicMock) -> None:
        result = find("snomed", "test")
        assert result.status == "network-error"

    @patch("wardsim_fhir.terminology.httpx.get", side_effect=httpx.ConnectError("fail"))
    def test_verify_network_error(self, _mock: MagicMock) -> None:
        result = verify("snomed", "12345")
        assert result.status == "network-error"


class TestSnomedFind:
    @patch("wardsim_fhir.terminology.httpx.post")
    def test_find_snomed_success(self, mock_post: MagicMock) -> None:
        mock_post.return_value = _mock_response(
            200,
            {
                "expansion": {
                    "contains": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "239873007",
                            "display": "Osteoarthritis of knee",
                        },
                        {
                            "system": "http://snomed.info/sct",
                            "code": "12345",
                            "display": "Unrelated concept",
                        },
                    ]
                }
            },
        )
        result = find("snomed", "osteoarthritis knee", limit=5)
        assert result.status == "ok"
        assert len(result.matches) == 1
        assert result.matches[0].code == "239873007"

    @patch("wardsim_fhir.terminology.httpx.post")
    def test_find_snomed_no_results(self, mock_post: MagicMock) -> None:
        mock_post.return_value = _mock_response(200, {"expansion": {"contains": []}})
        result = find("snomed", "xyznonexistent")
        assert result.status == "not-found"


class TestSnomedVerify:
    @patch("wardsim_fhir.terminology.httpx.get")
    def test_verify_snomed_active(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(
            200,
            {
                "parameter": [
                    {"name": "display", "valueString": "Osteoarthritis of knee"},
                    {
                        "name": "property",
                        "part": [
                            {"name": "code", "valueCode": "inactive"},
                            {"name": "value", "valueBoolean": False},
                        ],
                    },
                ]
            },
        )
        result = verify("snomed", "239873007", hint="knee")
        assert result.status == "ok"
        assert result.active is True
        assert result.matches_hint is True
        assert result.display == "Osteoarthritis of knee"

    @patch("wardsim_fhir.terminology.httpx.get")
    def test_verify_snomed_not_found(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(404, {})
        result = verify("snomed", "00000")
        assert result.status == "not-found"


class TestLoincFind:
    @patch("wardsim_fhir.terminology.httpx.get")
    def test_find_loinc(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(
            200,
            [1, ["8867-4"], None, [["Heart rate"]]],
        )
        result = find("loinc", "heart rate")
        assert result.status == "ok"
        assert result.matches[0].code == "8867-4"
        assert result.matches[0].display == "Heart rate"


class TestLoincVerify:
    @patch("wardsim_fhir.terminology.httpx.get")
    def test_verify_loinc(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(
            200,
            [1, ["8867-4"], None, [["Heart rate"]]],
        )
        result = verify("loinc", "8867-4", hint="heart")
        assert result.status == "ok"
        assert result.active is True

    @patch("wardsim_fhir.terminology.httpx.get")
    def test_verify_loinc_not_found(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(200, [0, [], None, []])
        result = verify("loinc", "99999-9")
        assert result.status == "not-found"


class TestIcd10cmFind:
    @patch("wardsim_fhir.terminology.httpx.get")
    def test_find_icd10cm(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(
            200,
            [1, ["M17.11"], None, [["M17.11", "Primary osteoarthritis, right knee"]]],
        )
        result = find("icd10cm", "osteoarthritis knee")
        assert result.status == "ok"
        assert result.matches[0].code == "M17.11"


class TestRxnormFind:
    @patch("wardsim_fhir.terminology.httpx.get")
    def test_find_rxnorm(self, mock_get: MagicMock) -> None:
        def side_effect(url: str, **kwargs: object) -> httpx.Response:
            if "rxcui.json" in url:
                return _mock_response(200, {"idGroup": {"rxnormId": ["161"]}})
            if "property.json" in url:
                return _mock_response(
                    200,
                    {
                        "propConceptGroup": {
                            "propConcept": [{"propValue": "Acetaminophen"}]
                        }
                    },
                )
            return _mock_response(404, {})

        mock_get.side_effect = side_effect
        result = find("rxnorm", "acetaminophen")
        assert result.status == "ok"
        assert result.matches[0].display == "Acetaminophen"


class TestCvxFind:
    @patch("wardsim_fhir.terminology._load_cvx")
    def test_find_cvx(self, mock_load: MagicMock) -> None:
        mock_load.return_value = [
            ("03", "MMR", "measles, mumps and rubella virus vaccine", "Active"),
            ("08", "Hep B", "hepatitis B vaccine", "Active"),
        ]
        result = find("cvx", "hepatitis")
        assert result.status == "ok"
        assert result.matches[0].code == "08"

    @patch("wardsim_fhir.terminology._load_cvx")
    def test_verify_cvx(self, mock_load: MagicMock) -> None:
        mock_load.return_value = [
            ("03", "MMR", "measles, mumps and rubella virus vaccine", "Active"),
        ]
        result = verify("cvx", "03")
        assert result.status == "ok"
        assert result.active is True

    @patch("wardsim_fhir.terminology._load_cvx")
    def test_verify_cvx_not_found(self, mock_load: MagicMock) -> None:
        mock_load.return_value = []
        result = verify("cvx", "999")
        assert result.status == "not-found"


class TestResultSerialization:
    def test_find_result_to_dict(self) -> None:
        r = FindResult(
            status="ok",
            system="http://snomed.info/sct",
            matches=[CodeMatch(code="123", display="Test")],
        )
        d = r.to_dict()
        assert d["status"] == "ok"
        assert d["matches"][0]["code"] == "123"

    def test_verify_result_to_dict(self) -> None:
        r = VerifyResult(
            status="ok",
            system="http://snomed.info/sct",
            code="123",
            display="Test",
            active=True,
            matches_hint=True,
        )
        d = r.to_dict()
        assert d["active"] is True


def _mock_response(status_code: int, json_data: object) -> httpx.Response:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=resp
        )
    else:
        resp.raise_for_status.return_value = None
    return resp
