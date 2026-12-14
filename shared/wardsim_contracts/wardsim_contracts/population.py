# SPDX-License-Identifier: Apache-2.0
"""The population contracts (part 3, H69).

A **population sample** is what the simulator writes when asked for the patients a population
would bring, with no hospital: for a calendar start, a number of days and a seed, with optional
overrides by address. For sources that **arrive**, each arrival's time and source; for sources
that are **booked**, a stated number of bookings with no times. For both: journey, acuity,
needs, the services asked for, clinical durations, the course of the condition, and whether a
booking is kept. Its identity says what it was drawn from.

A **population result** is what the calibrator's first stage hands its second: the effective
population, the addresses it settled (frozen), those it held back, and how it ended.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class SampledPatient(_Model):
    id: str
    journey: str
    acuity: str = ""
    needs: dict[str, str] = Field(default_factory=dict)
    services: tuple[str, ...] = ()
    #: Clinical durations in seconds, by need.
    durations: dict[str, float] = Field(default_factory=dict)
    #: The course of the condition: ``worsens`` (1 or 0), and if it does, ``onset`` (seconds
    #: after arrival) and ``rate`` (level an hour).
    course: dict[str, float] | None = None


class SampledArrival(_Model):
    source: str
    ordinal: int
    #: Simulated seconds after the calendar start.
    at: float
    patient: SampledPatient


class SampledBooking(_Model):
    source: str
    ordinal: int
    kept: bool
    no_show: bool = Field(alias="noShow")
    cancelled: bool
    patient: SampledPatient


class SampleIdentity(_Model):
    build: str
    population: str
    #: The population package's hash, and a digest of its resolved parameters with overrides.
    package_hash: str = Field(alias="packageHash")
    parameters_digest: str = Field(alias="parametersDigest")
    start: str
    days: float
    bookings: dict[str, int] = Field(default_factory=dict)
    seed: int
    overrides: dict[str, Any] = Field(default_factory=dict)
    #: A digest of everything above: the sample's identity.
    digest: str


class PopulationSample(_Model):
    contract: Literal["wardsim.population-sample/1"] = "wardsim.population-sample/1"
    identity: SampleIdentity
    #: The demand sources and their kind (``arrival`` or ``booking``).
    sources: dict[str, Literal["arrival", "booking"]]
    arrivals: tuple[SampledArrival, ...] = ()
    bookings: tuple[SampledBooking, ...] = ()


class PopulationResult(_Model):
    """Stage one's hand-over to stage two. Written whether or not a package was."""

    contract: Literal["wardsim.population-result/1"] = "wardsim.population-result/1"
    #: The population to run on: a package id (the base, or the one stage one wrote), its hash,
    #: and any overrides still applied.
    population: str
    package_hash: str = Field(alias="packageHash")
    overrides: dict[str, Any] = Field(default_factory=dict)
    digest: str
    #: Addresses stage one settled: no hospital calibration may name them.
    frozen: tuple[str, ...] = ()
    #: Addresses held back for the hospital stage.
    held_back: tuple[str, ...] = Field((), alias="heldBack")
    ending: Literal["fitted", "partly-fitted", "not-fitted", "unchanged"]
    #: The package stage one wrote, if it wrote one.
    written: str | None = None
    standard: str
    calibration: str
