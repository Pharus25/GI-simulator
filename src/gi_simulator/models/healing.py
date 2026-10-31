"""Inputs and theoretical results for one healing instance."""
from typing import Literal
from pydantic import Field, field_validator, model_validator

from enka.models.gi import Character

from .base import StrictModel, _percent_to_ratio
from .buffs import Buff
from gi_simulator.equipment.models import EquipmentState
from .enums import ScalingStat
from .artifacts import ArtifactBuild, validate_artifact_target
from .weapons import WeaponBuild, validate_weapon_target


class Healing(StrictModel):
    name: str
    scaling_stat: ScalingStat = ScalingStat.ATTACK
    multiplier: float = Field(ge=0, allow_inf_nan=False)  # 百分数输入
    flat: float = Field(default=0, ge=0, allow_inf_nan=False)

    @field_validator('multiplier', mode='before')
    @classmethod
    def percent_to_ratio(cls, value):
        return _percent_to_ratio(value)


class HealingRequest(StrictModel):
    scaling_owner: Literal['caster', 'target'] = 'caster'
    caster_equipment_state: EquipmentState | None = None
    target_equipment_state: EquipmentState | None = None

    caster: Character
    target: Character
    healing: Healing
    caster_artifacts: ArtifactBuild | None = None
    target_artifacts: ArtifactBuild | None = None
    caster_weapon: WeaponBuild | None = None
    target_weapon: WeaponBuild | None = None
    caster_off_field: bool = False
    target_off_field: bool = False
    caster_buffs: list[Buff] = Field(default_factory=list)
    target_buffs: list[Buff] = Field(default_factory=list)

    @model_validator(mode='after')
    def check_equipment(self):
        validate_artifact_target(self.caster, self.caster_artifacts)
        validate_artifact_target(self.target, self.target_artifacts)
        validate_weapon_target(self.caster, self.caster_weapon)
        validate_weapon_target(self.target, self.target_weapon)
        return self


class HealingResult(StrictModel):
    name: str
    amount: float  # 理论治疗量，不受目标当前血量限制
    scaling_stat_value: float
    multiplier: float  # 小数比例
    flat: float
    healing_bonus: float
    incoming_healing_bonus: float


class TargetHealingResult(StrictModel):
    target_index: int
    target_id: int
    healing: HealingResult
