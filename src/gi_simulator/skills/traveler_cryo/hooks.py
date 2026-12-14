"""旅行者（冰）引擎 Hook 入口：委托给 mechanics。"""
from . import mechanics

# 突破一的冰伤转化无法被其他附魔覆盖，须早于其他角色的附魔检查执行。
HOOK_ORDER = {'before_hit': 1}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_own_hit(request, resolution, context, effects, health_events)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        buffs=buffs,
        before_hit=before_hit,
        after_hit=after_hit,
        reaction_capabilities=mechanics.reaction_capabilities,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
        on_reaction_damage=mechanics.on_reaction_damage,
        on_event=mechanics.on_event,
    )
