from gi_simulator import FavoniusInputs, TenacityInputs
"""Run with python -m examples.vodyanitsa. Times and trigger gates are explicit."""
from gi_simulator import (
    ActionRequest, PartyMember, HitContext, Skill, load_character, load_weapon,
    artifacts_from_stats, initialize_health, calculate_action, apply_action_result,
    switch_active_member, record_combat_events, ReactionEvent, NightsoulBurstEvent,
    VortexEvent, StellarDamageEvent, get_character_report, TraceCollector,
)
from gi_simulator.skills.vodyanitsa import actions as vodyanitsa


def main():
    request = ActionRequest(action=vodyanitsa.cast_skill(), party=[PartyMember(character=load_character('vodyanitsa'), constellation=6, weapon=load_weapon('讨龙英杰谭', refinement=5), artifacts=artifacts_from_stats(main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'), substats={'hp_percent': 30}, sets={'千岩牢固': 4})), PartyMember(character=load_character('kaeya'), weapon=load_weapon('西风剑', refinement=5))], hit_contexts=[HitContext(equipment_inputs={'vodyanitsa': {'artifact:tenacityofthemillelith': TenacityInputs(ready=True)}})])
    request = initialize_health(request, {'kaeya': .35})
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    request, events = switch_active_member(request, 1)
    print('切人事件:', TraceCollector(context=request).format_value(events))
    request.action = vodyanitsa.cast_healing_tick()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    # The caller confirms that the next horn attack and its 0.5s equipment gate are due.
    request.action = vodyanitsa.cast_horn_tick()
    request.hit_contexts = [HitContext(equipment_inputs={'vodyanitsa': {'artifact:tenacityofthemillelith': TenacityInputs(ready=True)}})]
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    request = request.model_copy(update={'caster_index': 1, 'action': Skill(name='队友冰伤', multiplier=100, element='cryo', damage_type='skill'), 'hit_contexts': [HitContext(critical=True, equipment_inputs={'kaeya': {'weapon:favoniussword': FavoniusInputs(ready=True)}})]})
    result = calculate_action(request, print_buffs=True)
    print('西风产球（尚未拾取）:', TraceCollector(context=request).format_value(result.energy_events))

    # A separate Scroll build illustrates events without auto-casting or auto-inferring auras.
    request = ActionRequest(action=vodyanitsa.cast_skill(), party=[
        PartyMember(character=load_character('vodyanitsa'), constellation=6,
            artifacts=artifacts_from_stats(
                main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
                substats={}, sets={'烬城勇者绘卷': 4})),
        PartyMember(character=load_character('kachina')),
        PartyMember(character=load_character('vesna')),
    ], active_index=2)
    request = apply_action_result(request, calculate_action(request))
    result = record_combat_events(request, [
        ReactionEvent(source_id='vodyanitsa', reaction='freeze', elements=['hydro', 'cryo']),
        NightsoulBurstEvent(source_id='kachina'),  # Caller confirms Kachina's external event.
    ])
    print('绘卷:', '\n'.join(result.buff_log))
    request = apply_action_result(request, result)
    result = record_combat_events(request, [
        VortexEvent(kind='vortex_created', source_id='vesna'),
        StellarDamageEvent(source_id='vesna', base_damage=1000),
    ])
    print('外部星扩散计算所需修正:', TraceCollector(context=request).format_value(
        get_character_report(result, 'vodyanitsa').stellar_modifiers))


if __name__ == '__main__':
    main()
