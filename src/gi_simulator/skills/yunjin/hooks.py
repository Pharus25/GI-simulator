"""云堇：战斗 Hook 分发。"""
from . import mechanics

# 飞云旗阵是追加基础伤害，与申鹤冰翎同属命中前修正。
HOOK_ORDER = {'before_hit': 45}


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_flag(request, resolution, context, effects)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        before_hit=before_hit,
        on_event=on_event,
    )
