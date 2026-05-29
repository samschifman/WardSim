# SPDX-License-Identifier: Apache-2.0
"""Tests for TransactionBundleBuilder."""

from __future__ import annotations

import pytest
from fhir.resources.R4B.patient import Patient
from wardsim_fhir.bundle_builder import TransactionBundleBuilder


def _make_patient(family: str = "Test") -> Patient:
    return Patient(name=[{"given": ["A"], "family": family}])


def test_build_empty_bundle() -> None:
    builder = TransactionBundleBuilder()
    bundle = builder.build()
    assert bundle.type == "transaction"
    assert bundle.entry is None


def test_add_resource_generates_uuid_fullurl() -> None:
    builder = TransactionBundleBuilder()
    urn = builder.add(_make_patient())
    assert urn.startswith("urn:uuid:")
    bundle = builder.build()
    assert bundle.entry is not None
    assert len(bundle.entry) == 1
    assert bundle.entry[0].fullUrl == urn


def test_add_resource_sets_request() -> None:
    builder = TransactionBundleBuilder()
    builder.add(_make_patient())
    bundle = builder.build()
    assert bundle.entry is not None
    req = bundle.entry[0].request
    assert req is not None
    assert req.method == "POST"
    assert req.url == "Patient"


def test_ref_returns_correct_urn() -> None:
    builder = TransactionBundleBuilder()
    urn = builder.add(_make_patient(), label="patient1")
    assert builder.ref("patient1") == urn


def test_ref_unknown_label_raises() -> None:
    builder = TransactionBundleBuilder()
    with pytest.raises(KeyError, match="no_such"):
        builder.ref("no_such")


def test_multiple_resources() -> None:
    builder = TransactionBundleBuilder()
    builder.add(_make_patient("A"))
    builder.add(_make_patient("B"))
    bundle = builder.build()
    assert bundle.entry is not None
    assert len(bundle.entry) == 2


def test_duplicate_label_raises() -> None:
    builder = TransactionBundleBuilder()
    builder.add(_make_patient(), label="dup")
    with pytest.raises(ValueError, match="Duplicate label"):
        builder.add(_make_patient(), label="dup")


def test_labels_returns_copy_of_mapping() -> None:
    builder = TransactionBundleBuilder()
    urn_a = builder.add(_make_patient("A"), label="a")
    urn_b = builder.add(_make_patient("B"), label="b")
    labels = builder.labels
    assert labels == {"a": urn_a, "b": urn_b}
    labels["c"] = "urn:uuid:fake"
    assert "c" not in builder.labels
