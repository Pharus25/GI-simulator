"""引擎阶段委托给命名规则；只填写需要的回调。"""
from . import mechanics

# 仙力助推与突破四增伤同属命中前附加基础伤害，与申鹤冰翎同级。
HOOK_ORDER = {'before_hit': 45}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def validate_action(request, contexts):
    return mechanics.validate_action(request, contexts)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        buffs=buffs,
        validate_action=validate_action,
        before_hit=before_hit,
        after_hit=after_hit,
    )
