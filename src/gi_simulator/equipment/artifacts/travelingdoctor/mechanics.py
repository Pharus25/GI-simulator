"""游医：施放元素爆发时恢复生命值；二件套由 ARTIFACT_RULES 收集。gcsim 未实现该套装。"""
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.healing import Healing
from .definition import BURST_HEAL

NAME = '游医·施放爆发'


def burst_heal_effects():
    """一次治疗：按装备者生命值上限的 20% 回复装备者自身（以装备者为施放者结算）。"""
    return ActionEffects(healings=[HealingEffect(
        scaling_owner='target', target='caster',
        healing=Healing(name=NAME, scaling_stat=ScalingStat.HP, multiplier=BURST_HEAL))])
