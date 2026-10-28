"""Artifact configuration models. Percentages are stored as percentage points."""
import math
from typing import Literal

from pydantic import Field, field_validator, model_validator

from .base import StrictModel

DamageType = Literal['normal', 'charged', 'plunge', 'skill', 'burst']
ArtifactSlot = Literal['flower', 'feather', 'sands', 'goblet', 'circlet']
SUBSTATS = (
    'flat_hp', 'flat_attack', 'flat_defense', 'hp_percent', 'attack_percent',
    'defense_percent', 'crit_rate', 'crit_damage', 'elemental_mastery', 'energy_recharge',
)
ELEMENT_STATS = {f'{element}_damage_bonus' for element in
                 ('pyro', 'hydro', 'anemo', 'electro', 'dendro', 'cryo', 'geo', 'physical')}
MAIN_STATS = {
    'flower': {'flat_hp'}, 'feather': {'flat_attack'},
    'sands': {'hp_percent', 'attack_percent', 'defense_percent', 'elemental_mastery', 'energy_recharge'},
    'goblet': {'hp_percent', 'attack_percent', 'defense_percent', 'elemental_mastery'} | ELEMENT_STATS,
    'circlet': {'hp_percent', 'attack_percent', 'defense_percent', 'elemental_mastery',
                'crit_rate', 'crit_damage', 'healing_bonus'},
}


def validate_stat_values(values, allowed):
    if not isinstance(values, dict):
        raise ValueError('Stats must be a mapping')
    for key, value in values.items():
        if key not in allowed:
            raise ValueError(f'Unknown or disallowed artifact stat: {key}')
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f'{key} must be a finite non-negative number')
    return values


def validate_artifact_target(character, artifacts):
    if artifacts is not None and getattr(character, 'artifacts', []):
        raise ValueError('Character already has artifacts; use load_character() and import the equipment separately')


class ArtifactPiece(StrictModel):
    slot: ArtifactSlot
    main_stat: str
    main_value: float = Field(ge=0, allow_inf_nan=False, strict=True)
    rarity: int = Field(default=5, ge=1, le=5, strict=True)
    level: int = Field(default=20, ge=0, strict=True)
    original_set_id: int | None = Field(default=None, ge=0, strict=True)
    substats: dict[str, float] = Field(default_factory=dict)

    @field_validator('substats', mode='before')
    @classmethod
    def validate_substats(cls, value):
        return validate_stat_values(value, SUBSTATS)

    @model_validator(mode='after')
    def check_piece(self):
        if self.main_stat not in MAIN_STATS[self.slot]:
            raise ValueError(f'Invalid {self.slot} main stat: {self.main_stat}')
        if self.level > 4 * self.rarity:
            raise ValueError('Artifact level exceeds rarity maximum')
        return self


class ArtifactBuild(StrictModel):
    pieces: list[ArtifactPiece] = Field(min_length=1, max_length=5)
    substats: dict[str, float] = Field(default_factory=dict)
    sets: dict[str, int] = Field(default_factory=dict)
    mode: Literal['manual', 'rolls', 'enka'] = 'manual'
    roll_counts: dict[str, int] = Field(default_factory=dict)

    @field_validator('substats', mode='before')
    @classmethod
    def validate_substats(cls, value):
        return validate_stat_values(value, SUBSTATS)

    @field_validator('sets', mode='before')
    @classmethod
    def validate_sets(cls, value):
        if not isinstance(value, dict) or any(
            not isinstance(key, str) or type(count) is not int or not 1 <= count <= 5
            for key, count in value.items()
        ):
            raise ValueError('sets must map canonical set keys to integer piece counts (1..5)')
        return value

    @field_validator('roll_counts', mode='before')
    @classmethod
    def validate_counts(cls, value):
        validate_stat_values(value, SUBSTATS)
        if any(type(count) is not int for count in value.values()):
            raise ValueError('Roll counts must be integers')
        return value

    @model_validator(mode='after')
    def check_build(self):
        if len({piece.slot for piece in self.pieces}) != len(self.pieces):
            raise ValueError('Duplicate artifact slots')
        if sum(self.sets.values()) > len(self.pieces):
            raise ValueError('Set counts exceed equipped artifact count')
        if self.mode == 'enka':
            totals = {}
            for piece in self.pieces:
                for stat, value in piece.substats.items():
                    totals[stat] = totals.get(stat, 0) + value
            if totals != self.substats:
                raise ValueError('Enka aggregate substats must match the imported pieces')
        return self

    def to_display_dict(self) -> dict:
        from gi_simulator.equipment.artifacts.builds import artifact_summary
        return artifact_summary(self)

    def to_display_json(self, *, indent: int | None = 2) -> str:
        import json
        return json.dumps(self.to_display_dict(), ensure_ascii=False, indent=indent)
