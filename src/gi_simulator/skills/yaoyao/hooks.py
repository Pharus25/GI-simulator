"""瑶瑶的战斗钩子：状态初始化。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import initialize


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(initialize=initialize)
