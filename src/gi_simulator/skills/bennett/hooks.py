"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_c6_infusion(request, resolution, context, effects)


# 六命附魔改写本段元素，须在其他读取元素的命中前修正之前执行（同万叶六命）。
HOOK_ORDER = {'before_hit': 5}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit)
