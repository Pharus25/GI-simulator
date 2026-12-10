"""引擎阶段委托给芭芭拉命名规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.on_hit_effects(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, buffs=buffs, after_hit=after_hit)
