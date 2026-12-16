"""祭礼系列：装备者在场时，新附着在自身的对应元素持续时间减少 40%。"""
from functools import partial

from gi_simulator.battle.hooks import BattleAdapter
from .definition import REDUCTION, element


def self_aura_duration(key, ctx, aura_element):
    return 1 - REDUCTION / 100 if aura_element == element(key) else 1.0


def battle_adapter(key):
    return BattleAdapter(self_aura_duration=partial(self_aura_duration, key))
