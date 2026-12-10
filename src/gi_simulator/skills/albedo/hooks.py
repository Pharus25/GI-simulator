"""引擎阶段委托给命名规则。"""
from . import mechanics


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=mechanics.initialize_state,
        buffs=mechanics.collect_buffs,
        before_hit=mechanics.before_hit,
        on_party_damage=mechanics.on_party_damage,
        on_reaction_damage=mechanics.on_reaction_damage,
        on_event=mechanics.on_event,
    )
