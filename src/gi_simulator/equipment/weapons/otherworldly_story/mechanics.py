"""异世界行记：在场拾取元素微粒或晶球时按生命值上限回复装备者自身生命值。"""
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.healing import Healing
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME


def heal_effect(weapon):
    """一次能量沐浴回复：按被治疗者（装备者）生命值上限百分比回复生命值。"""
    meta, _, _, (healing_pct,) = resolve_weapon_properties(weapon)
    name = f'{meta["name"]}·{PASSIVE_NAME}'
    return ActionEffects(healings=[HealingEffect(
        scaling_owner='target',
        target='caster',
        healing=Healing(name=name, scaling_stat=ScalingStat.HP, multiplier=healing_pct),
    )])


class OtherworldlyStory(EquipmentEffect):
    """异世界行记被动由按帧战斗的粒子拾取事件触发。"""
