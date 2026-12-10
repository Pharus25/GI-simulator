"""林尼的战斗 Hook 注册入口。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_hit, before_hit, collect_buffs, initialize_state


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize_state,
        buffs=collect_buffs,
        before_hit=before_hit,
        after_hit=after_hit,
    )
