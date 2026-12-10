"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.apply_c2(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, after_hit=after_hit)
