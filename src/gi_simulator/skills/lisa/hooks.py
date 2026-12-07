"""引擎阶段委托给丽莎命名规则。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.on_hit_effects(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, after_hit=after_hit)
