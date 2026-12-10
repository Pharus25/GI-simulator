"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

# 夜莺之歌与战技 / 爆发的防御力部分是附加基础伤害，与申鹤冰翎同属命中前修正；结果不依赖相对顺序。
HOOK_ORDER = {'before_hit': 45}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit,
                          reaction_capabilities=mechanics.reaction_capabilities,
                          prepare_reaction_damage=mechanics.prepare_reaction_damage,
                          on_reaction_state=mechanics.reaction_state)
