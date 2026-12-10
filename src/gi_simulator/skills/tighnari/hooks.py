"""提纳里的角色钩子绑定。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_damage_phase, before_hit, collect_buffs, initialize_state, on_event


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize_state,
        buffs=collect_buffs,
        before_hit=before_hit,
        after_damage_phase=after_damage_phase,
        on_event=on_event,
    )
