"""Load bundled JSON records into validated domain models."""

import json
from importlib.resources import files
from typing import Dict, Type, TypeVar

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character, FightProp
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from gi_simulator.models import Skill
from gi_simulator.data.upstream import read_snapshot, character_properties

ModelT = TypeVar("ModelT", bound=BaseModel)


class _CharacterConfig(BaseModel):
    """Compact local character record, converted to Enka's native model."""

    model_config = ConfigDict(extra="forbid")

    id: int
    name: str
    level: int = Field(ge=1, le=100)
    element: Element
    stats: Dict[str, float]
    source_key: str | None = None
    ascension: int = Field(default=6, ge=0, le=6)

    @model_validator(mode="after")
    def validate_source_mode(self):
        if self.source_key and self.stats:
            raise ValueError("Use source_key or manual stats, not both")
        return self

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
    "energy_recharge": FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY,
    "healing_bonus": FightPropType.FIGHT_PROP_HEAL_ADD,
    "physical_damage_bonus": FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT,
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
    "energy_recharge",
    "healing_bonus",
    "physical_damage_bonus",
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


class _SkillConfig(Skill):
    multiplier: float = Field(default=0, ge=0)
    source_parameter: str | None = None
    default_level: int = Field(default=10, ge=1, le=15)

    @model_validator(mode="after")
    def validate_source_mode(self):
        if self.source_parameter and self.multiplier != 0:
            raise ValueError("Use source_parameter or manual multiplier, not both")
        return self


def load_skill_parameters(character_key: str, *, level: int = 10) -> dict:
    """Read raw gcsim parameters at one talent level; ratios stay ratios.

    Includes healing coefficients/flat values without treating healing as damage.
    Nested attack lists preserve the attack-sequence/hit grouping.
    """
    if type(level) is not int or not 1 <= level <= 15:
        raise ValueError("Skill level must be an integer from 1 to 15")

    def select(values):
        if isinstance(values[0], list):
            return [select(item) for item in values]
        return values[level - 1]

    return {key: select(values) for key, values in
            read_snapshot()["skill_parameters"][character_key].items()}


def _load_skill(character: str, key: str, *, level: int | None = None) -> Skill:
    """Shared implementation for generated character skill functions."""
    record = _load_record(f"skills/{character}.json", key, _SkillConfig)
    if record.source_parameter:
        selected = record.default_level if level is None else level
        if type(selected) is not int or not 1 <= selected <= 15:
            raise ValueError("Skill level must be an integer from 1 to 15")
        parts = record.source_parameter.split(".")
        values = read_snapshot()["skill_parameters"]
        for part in parts:
            values = values[int(part)] if isinstance(values, list) else values[part]
        multiplier = values[selected - 1]
    elif level is not None:
        raise ValueError("Manual skills do not have level-dependent data")
    data = record.model_dump(exclude={"source_parameter", "default_level"})
    # The model already stores a ratio; Skill validation accepts a percentage.
    data["multiplier"] = (multiplier if record.source_parameter else record.multiplier) * 100
    return Skill.model_validate(data)


def load_character(key: str, *, level: int | None = None, ascension: int | None = None) -> Character:
    """Load a bundled base character record as an Enka Character model."""
    try:
        record = _load_record("characters.json", key, _CharacterConfig)
    except KeyError:
        snapshot = read_snapshot()
        raw = snapshot["characters"][str(key)]
        record = _CharacterConfig(id=int(str(key).split('-')[0]), name=raw['name'],
                                  level=90, element=raw['Element'], stats={}, source_key=str(key))
    if record.source_key:
        raw, props = character_properties(read_snapshot(), record.source_key,
                                          record.level if level is None else level,
                                          record.ascension if ascension is None else ascension)
        record.level = record.level if level is None else level
        record.ascension = record.ascension if ascension is None else ascension
        record.id = int(record.source_key.split('-')[0])
        record.name = raw['name']
        record.element = _CharacterConfig.normalize_element(raw['Element'])
        record.stats = {name: props.get(str(prop.value), 0) * (100 if name in _PERCENT_STATS else 1)
                        for name, prop in _STAT_TYPES.items()}
    elif level is not None or ascension is not None:
        raise ValueError("Manual characters cannot be rescaled; configure source_key first")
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
        ascension=record.ascension,
        element=record.element,
        stats=stats,
    )
