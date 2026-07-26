from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from .models import Scenario

BUILTIN_SCENARIO_DIR = Path(__file__).parent / "scenarios"


def load_scenario_file(path: Path) -> Scenario:
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: expected a YAML mapping, got {type(raw).__name__}")
    try:
        return Scenario.model_validate(raw)
    except ValidationError as e:
        raise ValueError(f"{path}: invalid scenario\n{e}") from e


def load_scenarios(source: Path | None = None) -> list[Scenario]:
    source = source or BUILTIN_SCENARIO_DIR
    if source.is_file():
        return [load_scenario_file(source)]

    files = sorted(
        p for p in source.iterdir()
        if p.suffix in (".yaml", ".yml")
    )
    scenarios = [load_scenario_file(p) for p in files]

    seen: set[str] = set()
    for s in scenarios:
        if s.id in seen:
            raise ValueError(f"duplicate scenario id: {s.id}")
        seen.add(s.id)
    return scenarios
