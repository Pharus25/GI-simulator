"""引擎阶段委托给命名角色规则；只填写需要的回调。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.before_hit(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


# 突破一「裁锦」的岩元素附魔不可被班尼特六命（5）覆盖，须在其后执行，且早于读取元素的后续修正（20～50）。
HOOK_ORDER = {'before_hit': 10}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        before_hit=before_hit,
        after_hit=after_hit,
    )
