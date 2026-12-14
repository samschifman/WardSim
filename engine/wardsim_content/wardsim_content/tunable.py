# SPDX-License-Identifier: Apache-2.0
"""Tunable values (part 3, H64): an address for every number a calibration may move.

A parameter may be one number, values keyed by role or need, a table of shares, a curve, or a
distribution with several fields. An **address** names exactly one number of one parameter::

    <kind>/<parameter>[@<key>]/<field>[/<entry>]

    population/stay-length/median               a field of a distribution
    hospital/staffing@role-a/value               a value by key
    population/acuity-shares/table/2             one entry of a share table
    population/arrivals-by-hour/curve/3          one number of a curve

For each such number this module records its type (share, count, duration, rate, level), unit,
range, step and the constraints it belongs to, and refuses a value that breaks them. It moves
numbers only: no chain, step, journey, binding or disruption has an address.

Who may move: only values of ``Assumed`` or ``Low`` confidence (decision A1); ``Medium`` and
``High`` are listed as fixed. An ``Assumed`` value with no written range may move from half to
twice itself, within its type's limits; a ``Low`` value moves only inside a written range.
Physical capacity — places and equipment — is no parameter, so nothing can address it (A2).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from wardsim_content.loader import ContentError, Package
from wardsim_content.schema import Override, Parameter, ParameterKind, Value

ValueType = Literal["share", "count", "duration", "rate", "level"]
#: The fields of a value that are numbers a calibration might move, by distribution.
NUMBER_FIELDS: dict[str, tuple[str, ...]] = {
    "fixed": ("value",),
    "lognormal": ("median", "sigma"),
    "exponential": ("mean",),
    "uniform": ("low", "high"),
    "table": ("table",),
    "curve": ("curve",),
    "hours": (),
}
#: Relative tolerance on a constraint that a group of numbers keeps its sum.
SUM_TOLERANCE = 1e-6
DEFAULT_ASSUMED_FACTOR = (0.5, 2.0)
_ADDRESS = re.compile(
    r"^(?P<kind>hospital|population|behaviour)/(?P<parameter>[\w.\-]+)"
    r"(?:@(?P<key>[\w.\-+]+))?/(?P<field>value|median|sigma|mean|low|high|table|curve)"
    r"(?:/(?P<entry>[\w.\-+]+))?$"
)


class AddressError(ContentError):
    """An address that names no number of a parameter, or a value it may not take."""


@dataclass(frozen=True)
class Address:
    kind: str
    parameter: str
    key: str | None
    field: str
    entry: str | None = None

    def __str__(self) -> str:
        key = f"@{self.key}" if self.key else ""
        entry = f"/{self.entry}" if self.entry is not None else ""
        return f"{self.kind}/{self.parameter}{key}/{self.field}{entry}"

    @property
    def local(self) -> str:
        """The part a parameter's ``range`` is keyed by."""
        key = f"@{self.key}/" if self.key else ""
        entry = f"/{self.entry}" if self.entry is not None else ""
        return f"{key}{self.field}{entry}"


def parse_address(text: str) -> Address:
    found = _ADDRESS.match(text.strip())
    if found is None:
        raise AddressError(
            f"'{text}' is not an address of a number: <kind>/<parameter>[@<key>]/<field>[/<entry>]"
            " — a chain, step, journey, binding or disruption has none"
        )
    field_name = found["field"]
    if field_name in ("table", "curve") and found["entry"] is None:
        raise AddressError(f"'{text}': a {field_name} needs the entry it names")
    if field_name not in ("table", "curve") and found["entry"] is not None:
        raise AddressError(f"'{text}': a {field_name} has no entries")
    return Address(found["kind"], found["parameter"], found["key"], field_name, found["entry"])


def is_address(text: str) -> bool:
    return "/" in text


# ---------------------------------------------------------------- reading a value


def _value(parameter: Parameter, key: str | None) -> Value:
    if key is None:
        if parameter.value is None:
            raise AddressError(f"parameter '{parameter.name}' has values by key: name the key")
        return parameter.value
    if not parameter.by_key or key not in parameter.by_key:
        raise AddressError(f"parameter '{parameter.name}' has no value for key '{key}'")
    return parameter.by_key[key]


def read(parameter: Parameter, address: Address) -> float:
    value = _value(parameter, address.key)
    if address.field not in NUMBER_FIELDS[value.dist]:
        raise AddressError(f"{address}: a '{value.dist}' value has no number '{address.field}'")
    if address.field == "table":
        table = value.table or {}
        if address.entry not in table:
            raise AddressError(f"{address}: the table has no entry '{address.entry}'")
        return float(table[str(address.entry)])
    if address.field == "curve":
        curve = value.curve or ()
        index = _index(address, len(curve))
        return float(curve[index])
    number = getattr(value, address.field)
    if number is None or isinstance(number, str):
        raise AddressError(f"{address}: no number there")
    return float(number)


def _index(address: Address, length: int) -> int:
    try:
        index = int(str(address.entry))
    except ValueError as exc:
        raise AddressError(f"{address}: a curve's entry is a position") from exc
    if not 0 <= index < length:
        raise AddressError(f"{address}: the curve has {length} numbers")
    return index


def write(parameter: Parameter, address: Address, number: float) -> Parameter:
    """A copy of ``parameter`` with the one number at ``address`` replaced."""
    read(parameter, address)  # it must be there
    value = _value(parameter, address.key)
    if address.field == "table":
        new_value = value.model_copy(
            update={"table": {**(value.table or {}), str(address.entry): number}}
        )
    elif address.field == "curve":
        curve = list(value.curve or ())
        curve[_index(address, len(curve))] = number
        new_value = value.model_copy(update={"curve": tuple(curve)})
    else:
        new_value = value.model_copy(update={address.field: number})
    if address.key is None:
        return parameter.model_copy(update={"value": new_value})
    return parameter.model_copy(
        update={"by_key": {**(parameter.by_key or {}), address.key: new_value}}
    )


# ------------------------------------------------------------------- what may move


def value_type(parameter: Parameter, value: Value, field_name: str) -> ValueType:
    if parameter.kind in (ParameterKind.STAFF_COUNT, ParameterKind.STAFFING_LIMIT):
        return "count"
    if field_name == "sigma":
        return "level"
    if (
        value.unit == "share"
        or parameter.kind is ParameterKind.SHARE
        or parameter.name.endswith("-share")
    ):
        return "share"
    if value.unit in ("seconds", "minutes", "hours", "days"):
        return "duration"
    if value.unit in ("per_day", "per_hour", "per_year"):
        return "rate"
    return "level"


def type_limits(kind: ValueType, original: float) -> tuple[float, float]:
    if kind == "share":
        return 0.0, 1.0
    if kind == "count":
        return 1.0, math.inf
    if kind in ("duration", "rate"):
        return 0.0, math.inf
    return (0.0, math.inf) if original >= 0 else (-math.inf, math.inf)


@dataclass(frozen=True)
class Tunable:
    """One number a calibration may (or may not) move."""

    address: Address
    value: float
    type: ValueType
    unit: str
    confidence: str
    #: Whether a calibration may move it, and if not, why.
    movable: bool
    why_not: str = ""
    range: tuple[float, float] | None = None
    #: Where the range came from: ``written`` in content, or the ``assumed-default`` (A1).
    range_from: str = ""
    step: float | None = None
    constraints: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "address": str(self.address),
            "value": self.value,
            "type": self.type,
            "unit": self.unit,
            "confidence": self.confidence,
            "movable": self.movable,
            "whyNot": self.why_not or None,
            "range": list(self.range) if self.range else None,
            "rangeFrom": self.range_from or None,
            "step": self.step,
            "constraints": list(self.constraints),
        }


def _addresses(kind: str, parameter: Parameter) -> list[Address]:
    found: list[Address] = []
    values: list[tuple[str | None, Value]] = []
    if parameter.value is not None:
        values.append((None, parameter.value))
    for name, keyed in sorted((parameter.by_key or {}).items()):
        values.append((name, keyed))
    for key, value in values:
        for field_name in NUMBER_FIELDS[value.dist]:
            if field_name == "table":
                for entry in sorted(value.table or {}):
                    found.append(Address(kind, parameter.name, key, "table", entry))
            elif field_name == "curve":
                for index in range(len(value.curve or ())):
                    found.append(Address(kind, parameter.name, key, "curve", str(index)))
            elif isinstance(getattr(value, field_name), int | float):
                found.append(Address(kind, parameter.name, key, field_name))
    return found


def written_range(parameter: Parameter, address: Address) -> tuple[float, float] | None:
    ranges = parameter.range or {}
    for candidate in (address.local, f"@{address.key}/*" if address.key else None, "*"):
        if candidate is not None and candidate in ranges:
            low, high = ranges[candidate]
            return float(low), float(high)
    return None


def describe(kind: str, parameter: Parameter, address: Address) -> Tunable:
    value = _value(parameter, address.key)
    number = read(parameter, address)
    kind_of = value_type(parameter, value, address.field)
    limits = type_limits(kind_of, number)
    constraints = _constraints(parameter, value, address)
    step = 1.0 if kind_of == "count" else None
    common: dict[str, Any] = {
        "address": address,
        "value": number,
        "type": kind_of,
        "unit": value.unit,
        "confidence": parameter.confidence,
        "step": step,
        "constraints": constraints,
    }
    written = written_range(parameter, address)
    if parameter.confidence in ("Medium", "High"):
        return Tunable(
            **common,
            movable=False,
            why_not=f"{parameter.confidence} confidence",
            range=written,
            range_from="written" if written else "",
        )
    if kind_of == "count" and number < 1:
        return Tunable(**common, movable=False, why_not="a count of none stays none")
    if written is not None:
        low, high = max(written[0], limits[0]), min(written[1], limits[1])
        return Tunable(**common, movable=True, range=(low, high), range_from="written")
    if parameter.confidence == "Assumed":
        a, b = sorted((number * DEFAULT_ASSUMED_FACTOR[0], number * DEFAULT_ASSUMED_FACTOR[1]))
        low, high = max(a, limits[0]), min(b, limits[1])
        if kind_of == "count":
            low, high = max(1.0, math.floor(low)), max(1.0, math.ceil(high))
        return Tunable(**common, movable=True, range=(low, high), range_from="assumed-default")
    return Tunable(**common, movable=False, why_not="Low confidence and no range written")


def _constraints(parameter: Parameter, value: Value, address: Address) -> tuple[str, ...]:
    key = f"@{address.key}" if address.key else ""
    base = f"{address.kind}/{parameter.name}{key}"
    found: list[str] = []
    if address.field == "table" and (
        value.unit == "share" or parameter.kind is ParameterKind.SHARE
    ):
        found.append(f"sum:{base}/table")
    if address.field in ("low", "high"):
        found.append(f"order:{base}/low<high")
    return tuple(found)


def tunable_values(packages: tuple[Package, ...]) -> list[Tunable]:
    """Every number of every parameter of a configuration, in package order then address."""
    found: list[Tunable] = []
    for package in packages:
        kind = package.kind.value
        for name in sorted(package.parameters):
            parameter = package.parameters[name]
            for address in _addresses(kind, parameter):
                found.append(describe(kind, parameter, address))
    return found


# --------------------------------------------------------------- applying values


def _owner(packages: tuple[Package, ...], address: Address) -> Parameter:
    for package in reversed(packages):
        if package.kind.value == address.kind and address.parameter in package.parameters:
            return package.parameters[address.parameter]
    raise AddressError(f"{address}: no {address.kind} package of this run has that parameter")


def apply_addresses(
    packages: tuple[Package, ...],
    moves: dict[str, Any],
    *,
    calibration: bool = False,
) -> tuple[dict[str, Override], list[dict[str, Any]]]:
    """Overrides that put each addressed number where ``moves`` says.

    ``moves`` maps an address to a number, or to ``{"value": n, "beyond_range": true}``. A value
    outside its range is refused unless marked ``beyond_range`` (never in a calibration); a value
    that breaks a constraint (a share table's sum, low below high, a whole count) is refused
    with the reason. With ``calibration`` a number that is not movable is refused too.

    Returns the overrides by parameter name and what was moved, for the bundle.
    """
    changed: dict[str, Parameter] = {}
    moved: list[dict[str, Any]] = []
    for text in sorted(moves):
        address = parse_address(text)
        asked = moves[text]
        beyond = False
        if isinstance(asked, dict):
            beyond = bool(asked.get("beyond_range", False))
            asked = asked.get("value")
        if not isinstance(asked, int | float) or isinstance(asked, bool):
            raise AddressError(f"{address}: a number is needed, not {asked!r}")
        original = _owner(packages, address)
        current = changed.get(address.parameter, original)
        info = describe(address.kind, original, address)
        number = float(asked)
        if calibration and not info.movable:
            raise AddressError(f"{address} may not be moved by a calibration: {info.why_not}")
        if calibration and beyond:
            raise AddressError(f"{address}: a calibration never moves a value beyond its range")
        if info.type == "count" and number != round(number):
            raise AddressError(f"{address} is a count: {number} is not whole")
        limits = type_limits(info.type, info.value)
        if not limits[0] <= number <= limits[1]:
            raise AddressError(f"{address}: {number} is outside what a {info.type} may be")
        if info.range is not None and not beyond and not info.range[0] <= number <= info.range[1]:
            raise AddressError(
                f"{address}: {number} is outside its range {list(info.range)}; mark it "
                "beyond_range to run it anyway"
            )
        changed[address.parameter] = write(current, address, number)
        moved.append(
            {"address": str(address), "from": info.value, "to": number, "beyondRange": beyond}
        )
    for name, parameter in changed.items():
        _check_constraints(packages, name, parameter)
    overrides = {
        name: Override(value=p.value, by_key=p.by_key) for name, p in sorted(changed.items())
    }
    return overrides, moved


def _check_constraints(packages: tuple[Package, ...], name: str, parameter: Parameter) -> None:
    original = next(p.parameters[name] for p in reversed(packages) if name in p.parameters)
    pairs: list[tuple[str | None, Value, Value]] = []
    if parameter.value is not None and original.value is not None:
        pairs.append((None, original.value, parameter.value))
    for name_of_key, keyed in (parameter.by_key or {}).items():
        earlier = (original.by_key or {}).get(name_of_key)
        if earlier is not None:
            pairs.append((name_of_key, earlier, keyed))
    for key, before, after in pairs:
        where = f"{name}{'@' + key if key else ''}"
        is_share = after.unit == "share" or parameter.kind is ParameterKind.SHARE
        if after.table is not None and before.table is not None and is_share:
            was, now = sum(before.table.values()), sum(after.table.values())
            if abs(now - was) > SUM_TOLERANCE * max(1.0, abs(was)):
                raise AddressError(
                    f"{where}: the table's shares must still sum to {was:g} (they sum to {now:g});"
                    " move its entries together"
                )
        if after.low is not None and after.high is not None and after.low >= after.high:
            raise AddressError(
                f"{where}: low ({after.low:g}) must stay below high ({after.high:g})"
            )


def overrides_from(
    packages: tuple[Package, ...], overrides: dict[str, Any]
) -> tuple[dict[str, Override], list[dict[str, Any]]]:
    """A run set's overrides: by parameter name (a whole value, in a manifest's override form)
    or by address (one number). Both may be given; an address applies over a whole value."""
    refuse_mixed(overrides)
    whole = {k: Override.model_validate(v) for k, v in overrides.items() if not is_address(k)}
    by_address = {k: v for k, v in overrides.items() if is_address(k)}
    result = dict(whole)
    moved: list[dict[str, Any]] = []
    if by_address:
        from_address, moved = apply_addresses(packages, by_address)
        result.update(from_address)
    return result, moved


def refuse_mixed(overrides: dict[str, Any]) -> None:
    """A parameter is overridden whole or by address, not both at once."""
    whole = {k for k in overrides if not is_address(k)}
    addressed = {parse_address(k).parameter for k in overrides if is_address(k)}
    both = sorted(whole & addressed)
    if both:
        raise AddressError(f"overridden both whole and by address: {both}")


GENERATED_HEADER = (
    "# SPDX-License-Identifier: Apache-2.0\n"
    "# GENERATED by a calibration ({calibration}); do not edit by hand. It extends '{base}'\n"
    "# and holds only the parameters the calibration moved, each with what it replaced.\n"
)


def extend_package(
    packages: tuple[Package, ...],
    kind: str,
    base_id: str,
    new_id: str,
    moves: dict[str, float],
    calibrated: dict[str, str],
    out_dir: Path,
) -> list[str]:
    """Write a package extending ``base_id`` that holds only the parameters ``moves`` changes,
    each whole, with its ``traces_to`` kept and a ``calibrated`` entry (the value it replaced,
    the standard, the calibration's name and digest). Parameter values only: no unit, chain,
    journey, layout, binding or disruption. Returns the files written, sorted."""
    import yaml

    from wardsim_content.schema import Calibrated

    base = next(p for p in packages if p.kind.value == kind and p.id == base_id)
    by_parameter: dict[str, dict[str, float]] = {}
    for text, number in sorted(moves.items()):
        address = parse_address(text)
        if address.kind != kind:
            raise AddressError(f"{address} is not a {kind} parameter")
        by_parameter.setdefault(address.parameter, {})[text] = number
    overrides, _moved = apply_addresses((base,), moves, calibration=True)
    written: list[dict[str, Any]] = []
    for name in sorted(by_parameter):
        before = base.parameters[name]
        after = before.model_copy(
            update={
                "value": overrides[name].value,
                "by_key": overrides[name].by_key,
                "calibrated": Calibrated(
                    replaced=before.model_dump(
                        mode="json", exclude_none=True, include={"value", "by_key"}
                    ),
                    standard=calibrated["standard"],
                    calibration=calibrated["calibration"],
                    digest=calibrated["digest"],
                ),
            }
        )
        written.append(after.model_dump(mode="json", exclude_none=True))
    folder = Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    header = GENERATED_HEADER.format(calibration=calibrated["calibration"], base=base_id)
    manifest = {
        "id": new_id,
        "kind": kind,
        "version": "1",
        "extends": base_id,
        "description": f"{base_id}, calibrated by {calibrated['calibration']} against "
        f"{calibrated['standard']}. Parameter values only.",
    }
    (folder / "package.yaml").write_text(header + yaml.safe_dump(manifest, sort_keys=False))
    (folder / "parameters.yaml").write_text(
        header + yaml.safe_dump({"parameters": written}, sort_keys=False, width=100)
    )
    return ["package.yaml", "parameters.yaml"]
