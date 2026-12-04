"""引擎阶段委托给命名规则；只填写需要的回调。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def after_damage_phase(request, effects):
    return mechanics.after_damage_phase(request, effects)


def after_healing(request, phase, effects):
    return mechanics.after_healing(request, phase, effects)


def on_health_events(request, events, effects):
    return mechanics.on_health_events(request, events, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=initialize,
        buffs=buffs,
        before_hit=before_hit,
        after_hit=after_hit,
        after_damage_phase=after_damage_phase,
        after_healing=after_healing,
        on_health_events=on_health_events,
    )
