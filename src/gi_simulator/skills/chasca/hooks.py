"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def statuses(request):
    return mechanics.statuses(request)


def validate_switch(request, active_index):
    return mechanics.validate_switch(request, active_index)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, before_hit=before_hit, after_hit=after_hit, statuses=statuses,
                          validate_switch=validate_switch)
