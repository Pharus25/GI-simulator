"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

# 星烁转化改写本段分量，须早于其他角色读取本段的命中修正。
HOOK_ORDER = {'before_hit': 5}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def finalize_action(request, effects):
    return mechanics.finalize_action(request, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit,
                          finalize_action=finalize_action,
                          reaction_capabilities=mechanics.reaction_capabilities,
                          prepare_reaction_damage=mechanics.prepare_reaction_damage,
                          on_reaction_damage=mechanics.on_reaction_damage)
