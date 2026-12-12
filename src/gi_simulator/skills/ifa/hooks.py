"""伊法：引擎 Hook 绑定。"""
from . import mechanics


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=mechanics.initialize_state,
        buffs=mechanics.buffs,
        statuses=mechanics.statuses,
        on_event=mechanics.on_event,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
    )
