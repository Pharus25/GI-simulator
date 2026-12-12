"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

HOOK_ORDER = {'before_hit': 20, 'after_hit': 30}

def initialize(request):
    return mechanics.initialize_state(request)

def buffs(request, index):
    return mechanics.collect_buffs(request, index)

def before_hit(request, resolution, context, effects):
    mechanics.apply_cast_hp(request, resolution, context, effects)
    mechanics.apply_salon_damage_bonus(request, resolution, context, effects)
    mechanics.apply_c6_infusion(request, resolution, context, effects)

def after_hit(request, resolution, context, effects, health_events):
    return mechanics.resolve_hit_triggers(request, resolution, context, effects, health_events)

def prepare_action(request, effects):
    # 普世欢腾在爆发命中之前开启，初始伤害也享受一命的初始气氛值（gcsim 实测）。
    mechanics.start_fanfare_window(request, effects)


def after_action(request, effects):
    mechanics.toggle_arkhe_alignment(request, effects)
    mechanics.restore_energy_after_singer(request, effects)

def on_health_events(request, events, effects):
    mechanics.accumulate_fanfare_from_health(request, events, effects)
    mechanics.start_overflow_healing(request, events, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER,
        prepare_action=prepare_action,
        after_action=after_action,
        after_hit=after_hit,
        before_hit=before_hit,
        buffs=buffs,
        initialize=initialize,
        on_health_events=on_health_events)
