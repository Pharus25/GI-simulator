"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

# 突破四等按命中元素判定，须在改写元素的附魔（班尼特六命、万叶六命，order 5）之后执行；
# 四命与魔导·秘仪是附加基础伤害，与其他角色的附加值相加，结果不依赖相对顺序。
HOOK_ORDER = {'before_hit': 50}


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.before_hit(request, resolution, context, effects)


def on_reaction_damage(request, event, effects):
    return mechanics.on_reaction_damage(request, event, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def after_damage_phase(request, effects):
    return mechanics.after_damage_phase(request, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER, initialize=initialize, buffs=buffs, before_hit=before_hit,
                          after_hit=after_hit, after_damage_phase=after_damage_phase,
                          on_reaction_damage=on_reaction_damage)
