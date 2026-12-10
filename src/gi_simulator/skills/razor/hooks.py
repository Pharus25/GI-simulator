"""引擎阶段委托给雷泽命名规则；条件与效果由规则自身记录。"""
from gi_simulator.skills.hooks import CharacterHooks
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.before_hit_effects(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.on_hit_effects(request, resolution, context, effects)


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize,
        buffs=buffs,
        before_hit=before_hit,
        after_hit=after_hit,
    )
