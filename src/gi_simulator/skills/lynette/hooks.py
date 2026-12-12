"""引擎阶段委托给命名规则；只填写需要的回调。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_c6_infusion(request, resolution, context, effects)


# 先于其他附魔/元素读取 Hook 执行（如班尼特六命 before_hit=5 覆盖可被覆盖的附魔）。
HOOK_ORDER = {'before_hit': 4}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit)
