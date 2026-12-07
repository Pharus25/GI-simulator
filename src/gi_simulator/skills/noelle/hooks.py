"""诺艾尔：战斗 Hook 装配。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_hit, collect_buffs, initialize_state, on_event, on_health_events


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize_state,
        buffs=collect_buffs,
        after_hit=after_hit,
        on_health_events=on_health_events,
        on_event=on_event,
    )
