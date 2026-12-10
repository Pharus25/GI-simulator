"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.before_own_hit(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_own_hit(request, resolution, context, effects, health_events)


def finalize_action(request, effects):
    return mechanics.reduce_incoming(request, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, before_hit=before_hit, after_hit=after_hit,
                          finalize_action=finalize_action)
