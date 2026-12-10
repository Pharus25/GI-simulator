"""引擎阶段委托给命名规则；只填写需要的回调。"""


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    from .mechanics import after_hit, before_hit, initialize_state, on_event, prepare_reaction_damage
    return CharacterHooks(
        initialize=initialize_state,
        before_hit=before_hit,
        after_hit=after_hit,
        prepare_reaction_damage=prepare_reaction_damage,
        on_event=on_event,
    )
