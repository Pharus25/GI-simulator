"""绮良良：引擎阶段委托给命名规则。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import apply_a4_bonus


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(before_hit=apply_a4_bonus)
