"""引擎阶段委托给命名规则；只填写需要的回调。"""


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    from .mechanics import (
        after_hit,
        before_hit,
        collect_buffs,
        on_health_events,
        on_party_damage,
        on_reaction_damage,
    )

    return CharacterHooks(
        buffs=collect_buffs,
        before_hit=before_hit,
        after_hit=after_hit,
        on_party_damage=on_party_damage,
        on_reaction_damage=on_reaction_damage,
        on_health_events=on_health_events,
    )
