"""引擎阶段委托给北斗命名规则。"""
from . import mechanics


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks

    return CharacterHooks(
        initialize=mechanics.initialize_state,
        buffs=mechanics.collect_buffs,
        before_hit=mechanics.before_hit,
        after_hit=mechanics.after_hit,
        on_party_damage=mechanics.on_party_damage,
        finalize_action=mechanics.finalize_action,
        on_health_events=mechanics.on_health_events,
    )
