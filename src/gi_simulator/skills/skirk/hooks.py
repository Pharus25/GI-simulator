"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

HOOK_ORDER = {'before_hit': 10, 'after_hit': 20}

def initialize(request):
    return mechanics.initialize_state(request)

def before_hit(request, resolution, context, effects):
    mechanics.apply_death_crossing_bonus(request, resolution, context, effects)
    mechanics.apply_extinction_attack_bonus(request, resolution, context, effects)
    mechanics.consume_wither_charge(request, resolution, context, effects)

def after_hit(request, resolution, context, effects, health_events):
    return mechanics.resolve_hit_triggers(request, resolution, context, effects, health_events)

def validate_action(request, contexts):
    return mechanics.validate_action(request, contexts)

def after_damage_phase(request, effects):
    return mechanics.resolve_reaction_rift(request, effects)

def validate_switch(request, active_index):
    return mechanics.validate_switch(request, active_index)

def skill_level_bonuses(request):
    return mechanics.skill_level_bonuses(request)

def validate_request(request):
    return mechanics.validate_request(request)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER,
        after_damage_phase=after_damage_phase,
        after_hit=after_hit,
        before_hit=before_hit,
        initialize=initialize,
        skill_level_bonuses=skill_level_bonuses,
        validate_action=validate_action,
        validate_request=validate_request,
        validate_switch=validate_switch)
