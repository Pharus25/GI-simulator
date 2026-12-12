"""引擎阶段委托给命名规则；只填写需要的回调。"""
from . import mechanics


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=mechanics.initialize_state,
        before_hit=mechanics.before_hit,
        after_hit=mechanics.after_hit,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
        on_party_damage=mechanics.on_party_damage,
        on_reaction_damage=mechanics.on_reaction_damage,
    )
