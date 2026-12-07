"""罗莎莉亚：战斗阶段 Hook。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_hit, initialize_state


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize_state,
        after_hit=after_hit,
    )
