"""Load bundled JSON records into validated domain models."""

import json
from importlib.resources import files
from typing import Dict, Type, TypeVar

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character, FightProp
from pydantic import BaseModel, ConfigDict, Field, field_validator

from gi_simulator.models import Skill

ModelT = TypeVar("ModelT", bound=BaseModel)


class _CharacterConfig(BaseModel):
    """Compact local character record, converted to Enka's native model."""

    model_config = ConfigDict(extra="forbid")

    id: int
    name: str
    level: int = Field(ge=1, le=100)
    element: Element
    stats: Dict[str, float]

    @field_validator("element", mode="before")
    @classmethod
    def normalize_element(cls, value):
        if isinstance(value, str):
            normalized = value.casefold()
            for element in Element:
                if normalized in {element.name.casefold(), element.value.casefold()}:
                    return element
        return value


_STAT_TYPES = {
    "base_attack": FightPropType.FIGHT_PROP_BASE_ATTACK,
    "attack_percent": FightPropType.FIGHT_PROP_ATTACK_PERCENT,
    "base_hp": FightPropType.FIGHT_PROP_BASE_HP,
    "hp_percent": FightPropType.FIGHT_PROP_HP_PERCENT,
    "base_defense": FightPropType.FIGHT_PROP_BASE_DEFENSE,
    "defense_percent": FightPropType.FIGHT_PROP_DEFENSE_PERCENT,
    "elemental_mastery": FightPropType.FIGHT_PROP_ELEMENT_MASTERY,
    "crit_rate": FightPropType.FIGHT_PROP_CRITICAL,
    "crit_damage": FightPropType.FIGHT_PROP_CRITICAL_HURT,
    "fire_damage_bonus": FightPropType.FIGHT_PROP_FIRE_ADD_HURT,
    "water_damage_bonus": FightPropType.FIGHT_PROP_WATER_ADD_HURT,
    "wind_damage_bonus": FightPropType.FIGHT_PROP_WIND_ADD_HURT,
    "electro_damage_bonus": FightPropType.FIGHT_PROP_ELEC_ADD_HURT,
    "grass_damage_bonus": FightPropType.FIGHT_PROP_GRASS_ADD_HURT,
    "ice_damage_bonus": FightPropType.FIGHT_PROP_ICE_ADD_HURT,
    "rock_damage_bonus": FightPropType.FIGHT_PROP_ROCK_ADD_HURT,
}

_PERCENT_STATS = {
    "attack_percent",
    "hp_percent",
    "defense_percent",
    "crit_rate",
    "crit_damage",
    "fire_damage_bonus",
    "water_damage_bonus",
    "wind_damage_bonus",
    "electro_damage_bonus",
    "grass_damage_bonus",
    "ice_damage_bonus",
    "rock_damage_bonus",
}


def _load_record(filename: str, key: str, model: Type[ModelT]) -> ModelT:
    path = files("gi_simulator").joinpath("data", filename)
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Unable to load bundled data file: {}".format(filename)) from exc
    try:
        record = records[key]
    except KeyError as exc:
        raise KeyError("Unknown {} record: {}".format(filename, key)) from exc
    return model.model_validate(record)


def load_skill(key: str) -> Skill:
    return _load_record("skills.json", key, Skill)


def load_character(key: str) -> Character:
    """Load a bundled base character record as an Enka Character model."""
    record = _load_record("characters.json", key, _CharacterConfig)
    unknown_stats = set(record.stats) - _STAT_TYPES.keys()
    if unknown_stats:
        names = ", ".join(sorted(unknown_stats))
        raise ValueError(f"Unknown character stats in {key!r}: {names}")

    stats = {
        _STAT_TYPES[name]: FightProp(
            type=_STAT_TYPES[name],
            value=value / 100 if name in _PERCENT_STATS else value,
        )
        for name, value in record.stats.items()
    }
    # Enka's regular Character validation expects a complete API payload. This
    # compact bundled record has already been validated and supplies simulator fields.
    return Character.model_construct(
        id=record.id,
        name=record.name,
        level=record.level,
        element=record.element,
        stats=stats,
    )
