"""柯莱战斗钩子：将引擎阶段委托给命名规则。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import collect_buffs


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(buffs=collect_buffs)
