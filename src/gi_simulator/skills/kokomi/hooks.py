"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_garment_damage(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.garment_heal(request, resolution, context, effects)


def modify_healing(request, phase, healing, index, effects):
    return mechanics.apply_c2(request, phase, healing, index, effects)


def after_healing(request, phase, effects):
    return mechanics.apply_c6(request, phase, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, buffs=buffs, before_hit=before_hit, after_hit=after_hit,
                          modify_healing=modify_healing, after_healing=after_healing)
