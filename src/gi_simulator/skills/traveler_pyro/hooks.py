"""旅行者（火）：引擎阶段委托给命名角色规则。"""
from . import mechanics

# 六命的火元素在出手时就写入伤害（不会再被附魔覆盖）；这里只加六命暴伤与一命增伤。
HOOK_ORDER = {'before_hit': 1}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def statuses(request):
    return mechanics.statuses(request)


def before_hit(request, resolution, context, effects):
    return mechanics.before_hit(request, resolution, context, effects)


def on_party_damage(request, event, effects):
    return mechanics.on_party_damage(request, event, effects)


def on_reaction_damage(request, event, effects):
    return mechanics.on_party_damage(request, event, effects)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        buffs=buffs,
        statuses=statuses,
        before_hit=before_hit,
        on_party_damage=on_party_damage,
        on_reaction_damage=on_reaction_damage,
        on_event=on_event,
    )
