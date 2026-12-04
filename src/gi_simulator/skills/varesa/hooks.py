"""瓦雷莎：引擎战斗钩子。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_hit, before_hit, buffs, initialize_state, on_event, statuses


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize_state,
        buffs=buffs,
        statuses=statuses,
        before_hit=before_hit,
        after_hit=after_hit,
        on_event=on_event,
    )
