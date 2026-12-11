from dataclasses import dataclass
from pathlib import Path

import yaml

from app.domain.lesson import UnitSpec


@dataclass(frozen=True)
class UnitsConfig:
    base_url: str
    units: list[UnitSpec]


def load_units(path: Path) -> UnitsConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        base_url = data["base_url"]
        units = [
            UnitSpec(grade=int(entry["grade"]), unit=int(entry["unit"])) for entry in data["units"]
        ]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"{path} must have base_url and a list of units with grade and unit"
        ) from error
    if not units:
        raise ValueError(f"{path} lists no units")
    return UnitsConfig(base_url=base_url, units=units)
