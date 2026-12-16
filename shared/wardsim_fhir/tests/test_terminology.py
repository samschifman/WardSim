# SPDX-License-Identifier: Apache-2.0
"""Tests for terminology_lookup helper with mocked HTTP."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
from wardsim_fhir.terminology import (
    find,
    verify,
)


def test_a_system_it_does_not_know_is_said_so() -> None:
    assert find("unknown_system", "test").status == "unsupported-system"
    assert verify("unknown_system", "12345").status == "unsupported-system"


@patch("wardsim_fhir.terminology.httpx.get", side_effect=httpx.ConnectError("fail"))
@patch("wardsim_fhir.terminology.httpx.post", side_effect=httpx.ConnectError("fail"))
def test_a_server_that_cannot_be_reached_is_a_network_error(*_: MagicMock) -> None:
    assert find("snomed", "test").status == "network-error"
    assert verify("snomed", "12345").status == "network-error"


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

    @patch("wardsim_fhir.terminology.httpx.get")
    @patch("wardsim_fhir.terminology.httpx.post")
    def test_nothing_found_is_not_found(self, mock_post: MagicMock, mock_get: MagicMock) -> None:
        mock_post.return_value = _mock_response(200, {"expansion": {"contains": []}})
        assert find("snomed", "xyznonexistent").status == "not-found"
        mock_get.return_value = _mock_response(404, {})
        assert verify("snomed", "00000").status == "not-found"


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


class TestLoinc:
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

    @patch("wardsim_fhir.terminology.httpx.get")
    def test_verify_loinc(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(
            200,
            [1, ["8867-4"], None, [["Heart rate"]]],
        )
        result = verify("loinc", "8867-4", hint="heart")
        assert result.status == "ok"
        assert result.active is True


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
                    {"propConceptGroup": {"propConcept": [{"propValue": "Acetaminophen"}]}},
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
