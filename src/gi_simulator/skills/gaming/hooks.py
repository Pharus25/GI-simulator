"""嘉明：引擎 Hook 委托。"""
from gi_simulator.skills.hooks import CharacterHooks
from . import mechanics


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=mechanics.initialize_state,
        buffs=mechanics.collect_buffs,
        before_hit=mechanics.apply_hit_modifiers,
        after_hit=mechanics.on_charmed_cloudstrider_hit,
        on_health_events=mechanics.on_health_events,
    )
