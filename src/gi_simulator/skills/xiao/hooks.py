"""魈的战斗 Hook 注册。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_action, after_hit, collect_buffs, initialize_state


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize_state,
        buffs=collect_buffs,
        after_hit=after_hit,
        after_action=after_action,
    )
