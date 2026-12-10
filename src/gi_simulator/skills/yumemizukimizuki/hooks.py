"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=mechanics.initialize_state,
        buffs=mechanics.collect_buffs,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
        on_event=mechanics.on_event,
        on_party_damage=mechanics.on_party_damage,
        on_reaction_damage=mechanics.on_reaction_damage,
        modify_healing=mechanics.boost_self_snack_heal,
    )
