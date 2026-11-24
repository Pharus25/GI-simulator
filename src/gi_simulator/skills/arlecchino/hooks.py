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


# 红死之宴的火元素转化无法被附魔覆盖：先于其他改写元素的命中前修正（班尼特六命为 5）执行。
HOOK_ORDER = {'before_hit': 1}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit,
                          after_hit=after_hit, modify_healing=modify_healing)
