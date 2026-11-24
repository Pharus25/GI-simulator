"""Single-hit damage requests, results and display formatting."""
import json
from typing import List, Optional

from enka.models.gi import Character
from pydantic import Field, model_validator

from .base import StrictModel
from .buffs import Buff
from gi_simulator.equipment.models import EquipmentState
from .enemy import Enemy
from .enums import HitReaction, ScalingStat
from .skill import Skill
from .artifacts import ArtifactBuild, validate_artifact_target
from .weapons import WeaponBuild, validate_weapon_target
from .constellations import ConstellationLevel, constellation_level
from .trace import BuffUsage


class SimulationRequest(StrictModel):
    modifier_usages: list[BuffUsage] = Field(default_factory=list)
    equipment_state: EquipmentState | None = None
    resource_multiplier: float = Field(default=0, ge=0, allow_inf_nan=False)  # Ratio, e.g. 0.5 = 50% ATK
    talent_multiplier: float = Field(default=1, ge=0, allow_inf_nan=False)  # Multiplicative factor

    constellation: ConstellationLevel | None = None
    additive_base_damage: float = Field(default=0, ge=0, allow_inf_nan=False)
    character: Character  # 直接使用 Enka 的角色模型，包含装备和战斗属性
    artifacts: ArtifactBuild | None = None
    weapon: WeaponBuild | None = None
    off_field: bool = False
    equipment_snapshot: bool = False  # equipment_state/off_field 来自锁面板记录（仅影响明细标注）
    skill: Skill  # 本次计算的技能或伤害段
    buffs: List[Buff] = Field(default_factory=list)  # 本次伤害生效的所有增益和减益
    enemy: Enemy = Field(default_factory=Enemy)  # 受击敌人属性
    reaction: Optional[HitReaction] = None
    # 超激化 / 蔓激化加算使用的元素精通；None 时取本次面板。锁面板命中按实时精通结算（gcsim 同）。
    reaction_mastery: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # 锁面板命中时的实时装备状态与前后台：声明为 live 的装备增益按它们判断（如黄金剧团的后台加成）。
    live_equipment_state: EquipmentState | None = None
    live_off_field: bool | None = None

    @model_validator(mode='after')
    def check_equipment(self):
        constellation_level(self.character, self.constellation)
        validate_artifact_target(self.character, self.artifacts)
        validate_weapon_target(self.character, self.weapon)
        return self


class DamageBreakdown(StrictModel):
    reaction: HitReaction | None = None
    additive_reaction_damage: float = 0
    effective_talent_level: int | None = None
    resource_multiplier: float = 0
    talent_multiplier: float = 1

    additive_base_damage: float = 0
    scaling_stat: ScalingStat  # 技能倍率使用的属性
    scaling_stat_value: float  # 应用队伍增益后的属性值
    skill_multiplier: float  # 技能倍率
    damage_bonus_multiplier: float  # 增伤区最终倍率
    reaction_multiplier: float  # 反应区最终倍率
    defense_multiplier: float  # 敌人防御区最终倍率
    resistance_multiplier: float  # 敌人抗性区最终倍率


class DamageResult(StrictModel):
    # None distinguishes old results without provenance from a captured empty list.
    buff_usages: list[BuffUsage] | None = None
    non_critical: float  # 未暴击伤害
    critical: float  # 暴击伤害
    expected: float  # 按有效暴击率加权的期望伤害
    effective_crit_rate: float  # 计算后采用的暴击率，最高为 100%
    effective_crit_damage: float  # 计算后采用的暴击伤害
    breakdown: DamageBreakdown  # 伤害计算各乘区分解

    def to_display_dict(self) -> dict:
        """Display crit stats and skill multiplier as percentages (up to four decimals).

        Damage and stat values remain numeric. The model and its standard
        model_dump/model_dump_json output retain the original numeric ratios.
        """
        def percent(value: float) -> str:
            return f"{value * 100:.4f}".rstrip("0").rstrip(".") + "%"

        output = self.model_dump(mode="json")
        for field in ("effective_crit_rate", "effective_crit_damage"):
            output[field] = percent(output[field])
        output["breakdown"]["skill_multiplier"] = percent(self.breakdown.skill_multiplier)
        return output

    def to_display_json(self, *, indent: int | None = 2) -> str:
        """Serialize the percentage-formatted display data as JSON."""
        return json.dumps(self.to_display_dict(), ensure_ascii=False, indent=indent)
