"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def modify_healing(request, phase, healing, index, effects):
    return mechanics.modify_healing(request, phase, healing, index, effects)


def after_healing(request, phase, effects):
    return mechanics.after_healing(request, phase, effects)


def on_health_events(request, events, effects):
    return mechanics.on_health_events(request, events, effects)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, buffs=buffs, before_hit=before_hit, after_hit=after_hit,
                          modify_healing=modify_healing, after_healing=after_healing,
                          on_health_events=on_health_events, on_event=on_event)
