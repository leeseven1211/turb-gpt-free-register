"""优惠基准场景。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class Scenario:
    name: str
    values: tuple[str, ...]
    old_values: tuple[str, ...] | None = None
    compatibility_required: bool = True


def _make_scenarios(
    expected_codes: Sequence[str], *, names: Sequence[str] | None = None
) -> tuple[Scenario, ...]:
    from core.storage.benchmarks.promotion_payload import percentage_code as _percentage_code, synthetic_offer_definitions
    from tools.benchmarks.promotion_truth import _offer_key
    definitions = synthetic_offer_definitions()
    old_by_key = {
        _offer_key(definition): (
            "plus_50" if definition.plan == "plus" and definition.percentage == 50
            else f"{definition.plan}_{_percentage_code(definition.percentage)}"
        )
        for definition in definitions
    }
    for definition in definitions:
        key = _offer_key(definition)
        if definition.plan == "plus" and definition.percentage == 50:
            old_by_key[key] = f"plus_50_{definition.periods}m"
        elif definition.plan == "team":
            old_by_key[key] = "team_eligible"

    scenarios = [Scenario("无筛选", ())]
    for value in expected_codes:
        definition = next(
            item for item in definitions if _offer_key(item) == value
        )
        old_value = old_by_key[value]
        scenarios.append(
            Scenario(
                f"具体优惠:{value}",
                (value,),
                (old_value,),
                compatibility_required=not (
                    definition.plan == "go" and definition.percentage == 50
                ),
            )
        )
    scenarios.extend(
        (
            Scenario("Team", ("team_eligible",)),
            Scenario(
                "多选:Team+Plus",
                ("team_eligible", expected_codes[6]),
                ("team_eligible", "plus_50_1m"),
            ),
            Scenario(
                "多选:Go+Plus",
                ("go_100", expected_codes[7]),
                ("go_100", "plus_50_2m"),
            ),
            Scenario("兼容:free_trial", ("free_trial",)),
            Scenario("兼容:half_price", ("half_price",)),
        )
    )
    seen: set[tuple[str, ...]] = set()
    result: list[Scenario] = []
    for scenario in scenarios:
        if scenario.values not in seen:
            seen.add(scenario.values)
            result.append(scenario)
    if names is None:
        return tuple(result)
    selected = set(names)
    unknown = selected.difference(scenario.name for scenario in result)
    if unknown:
        raise ValueError(f"未知基准场景：{', '.join(sorted(unknown))}")
    return tuple(scenario for scenario in result if scenario.name in selected)
