"""引擎阶段委托给命名规则；只填写需要的回调。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_c6_crit_damage(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_ambush_hit(request, resolution, context, effects, health_events)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, before_hit=before_hit, after_hit=after_hit)
