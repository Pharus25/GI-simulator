"""引擎阶段委托给命名规则；只填写需要的回调。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import before_hit, initialize


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(initialize=initialize, before_hit=before_hit)
