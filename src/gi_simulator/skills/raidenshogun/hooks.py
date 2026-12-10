"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

# 愿力是追加基础伤害，与其他角色的附加值相加，结果不依赖相对顺序。
HOOK_ORDER = {'before_hit': 50}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def prepare_action(request, effects):
    return mechanics.prepare_action(request, effects)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, prepare_action=prepare_action,
                          before_hit=before_hit, after_hit=after_hit)
