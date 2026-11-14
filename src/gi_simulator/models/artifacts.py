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
TOTAL_STATS = set(SUBSTATS) | ELEMENT_STATS | {'healing_bonus'}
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


def sum_stat_values(groups):
    """Combine artifact stat mappings without modifying any input."""
    totals = {}
    for values in groups:
        for stat, value in values.items():
            totals[stat] = totals.get(stat, 0) + value
    return totals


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
        if len(self.substats) > 4:
            raise ValueError('Each artifact can have at most four substats')
        if self.main_stat in self.substats:
            raise ValueError('An artifact substat cannot match its main stat')
        return self


class ArtifactBuild(StrictModel):
    pieces: list[ArtifactPiece] = Field(default_factory=list, max_length=5)
    substats: dict[str, float] = Field(default_factory=dict)
    total_stats: dict[str, float] = Field(default_factory=dict)
    sets: dict[str, int] = Field(default_factory=dict)
    mode: Literal['manual', 'rolls', 'enka', 'pieces', 'totals'] = 'manual'
    roll_counts: dict[str, int] = Field(default_factory=dict)

    @model_validator(mode='before')
    @classmethod
    def prepare_input(cls, data):
        from gi_simulator.equipment.artifacts.builds import normalize_artifact_input
        return normalize_artifact_input(data)

    @field_validator('pieces', mode='before')
    @classmethod
    def copy_pieces(cls, value):
        if isinstance(value, (list, tuple)):
            return [piece.model_dump() if isinstance(piece, ArtifactPiece) else piece for piece in value]
        return value

    @field_validator('substats', mode='before')
    @classmethod
    def validate_substats(cls, value):
        return validate_stat_values(value, SUBSTATS)

    @field_validator('total_stats', mode='before')
    @classmethod
    def validate_totals(cls, value):
        return validate_stat_values(value, TOTAL_STATS)

    @field_validator('sets', mode='before')
    @classmethod
    def validate_sets(cls, value):
        from gi_simulator.data.artifacts import normalize_sets
        return normalize_sets(value)

    @field_validator('roll_counts', mode='before')
    @classmethod
    def validate_counts(cls, value):
        validate_stat_values(value, SUBSTATS)
        if any(type(count) is not int for count in value.values()):
            raise ValueError('Roll counts must be integers')
        return value

    @model_validator(mode='after')
    def check_build(self):
        if self.mode == 'totals':
            if not self.total_stats:
                raise ValueError('totals mode requires total_stats')
            if self.pieces or self.substats or self.roll_counts:
                raise ValueError('totals mode cannot include pieces, substats or roll_counts')
        else:
            if not self.pieces:
                raise ValueError('At least one artifact piece is required')
            if self.total_stats:
                raise ValueError('total_stats requires totals mode')
        if len({piece.slot for piece in self.pieces}) != len(self.pieces):
            raise ValueError('Duplicate artifact slots')
        if sum(self.sets.values()) > (5 if self.mode == 'totals' else len(self.pieces)):
            raise ValueError('Set counts exceed equipped artifact count')
        if self.mode in ('enka', 'pieces'):
            if self.roll_counts:
                raise ValueError(f'{self.mode} mode cannot include roll_counts')
            totals = sum_stat_values(piece.substats for piece in self.pieces)
            if totals != self.substats:
                raise ValueError('Aggregate substats must match the artifact pieces')
        elif any(piece.substats for piece in self.pieces):
            raise ValueError('Per-piece substats require pieces or enka mode')
        return self

    @property
    def main_stat_totals(self) -> dict[str, float]:
        return sum_stat_values({piece.main_stat: piece.main_value} for piece in self.pieces)

    @property
    def stat_totals(self) -> dict[str, float]:
        """Main and substat contributions only, excluding all set effects."""
        if self.mode == 'totals':
            return dict(self.total_stats)
        return sum_stat_values([self.substats, *({piece.main_stat: piece.main_value} for piece in self.pieces)])

    def to_display_dict(self) -> dict:
        from gi_simulator.equipment.artifacts.builds import artifact_summary
        return artifact_summary(self)

    def to_display_json(self, *, indent: int | None = 2) -> str:
        import json
        return json.dumps(self.to_display_dict(), ensure_ascii=False, indent=indent)
