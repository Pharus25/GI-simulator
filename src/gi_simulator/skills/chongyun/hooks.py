"""重云：引擎阶段委托给命名角色规则。"""
from . import mechanics

# 冰附魔优先级低于不可覆盖自身附魔（1）与班尼特六命火附魔（5），高于刻晴雷附魔（8）及读元素加伤钩子（20+）。
HOOK_ORDER = {"before_hit": 6}


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.before_hit(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks

    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        before_hit=before_hit,
        after_hit=after_hit,
    )
