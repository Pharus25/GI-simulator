"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

# 六命附魔改写本段元素，须在其他命中前修正读取元素之前执行。
HOOK_ORDER = {'before_hit': 5}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_c6(request, resolution, context, effects)


def on_event(request, event, effects):
    return mechanics.on_swirl(request, event, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit,
                          on_event=on_event)
