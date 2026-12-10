"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


def on_reaction_damage(request, event, effects):
    return mechanics.on_reaction_damage(request, event, effects)


def statuses(request):
    return mechanics.statuses(request)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, before_hit=before_hit, after_hit=after_hit, on_event=on_event,
                          on_reaction_damage=on_reaction_damage, statuses=statuses)
