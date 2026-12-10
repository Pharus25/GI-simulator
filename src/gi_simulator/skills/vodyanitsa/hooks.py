"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

HOOK_ORDER = {'before_hit': 30, 'after_hit': 10}

def initialize(request):
    return mechanics.initialize_state(request)

def buffs(request, index):
    return mechanics.collect_buffs(request, index)

def before_hit(request, resolution, context, effects):
    mechanics.apply_song_burst_bonus(request, resolution, context, effects)
    mechanics.consume_elemental_song_charge(request, resolution, context, effects)

def after_hit(request, resolution, context, effects, health_events):
    return mechanics.resolve_hit_triggers(request, resolution, context, effects, health_events)

def after_healing(request, phase, effects):
    mechanics.grant_spotlight_attack(request, phase, effects)
    mechanics.grant_healing_hp_layer(request, phase, effects)

def on_event(request, event, effects):
    return mechanics.resolve_combat_event(request, event, effects)

def statuses(request):
    return mechanics.statuses(request)

def prepare_healing(request, phase, effects):
    return mechanics.capture_healing_snapshot(request, phase, effects)

def modify_healing(request, phase, healing, target_index, effects):
    return mechanics.apply_low_health_healing(request, phase, healing, target_index, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
        on_reaction_state=mechanics.reaction_state,
        after_healing=after_healing,
        after_hit=after_hit,
        before_hit=before_hit,
        buffs=buffs,
        initialize=initialize,
        modify_healing=modify_healing,
        on_event=on_event,
        prepare_healing=prepare_healing,
        statuses=statuses)
