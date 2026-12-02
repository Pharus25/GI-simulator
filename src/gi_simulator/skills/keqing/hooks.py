"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.before_own_hit(request, resolution, context, effects)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


# 突破一雷元素附魔可被班尼特六命（5）覆盖，但须早于其他读取元素的命中前修正（20～50）。
HOOK_ORDER = {'before_hit': 8}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit,
                          on_event=on_event)
