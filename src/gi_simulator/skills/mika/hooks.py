"""引擎阶段委托给米卡命名规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.on_hit_effects(request, resolution, context, effects)


def on_party_damage(request, event, effects):
    return mechanics.on_party_damage(request, event, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=initialize,
        buffs=buffs,
        after_hit=after_hit,
        on_party_damage=on_party_damage,
    )
