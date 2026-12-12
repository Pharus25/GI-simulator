"""Run with PYTHONPATH=src python -m examples.ifa."""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    NightsoulBurstEvent,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.skills.ifa import actions as ifa

IFA_ID = 10000113


def show(request, label):
    state = request.character_states[IFA_ID]
    print(f'{label}: 夜魂加持 {state.blessing}，夜魂值 {state.nightsoul:.1f}，A4精通 {state.a4_em}，C4精通 {state.c4_em}')


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery'),
        substats={'elemental_mastery': 120, 'energy_recharge': 30},
        sets={'viridescentvenerer': 4},
    )
    request = ActionRequest(
        action=ifa.cast_skill(),
        party=[
            PartyMember(character=load_character('ifa'), constellation=2, artifacts=artifacts),
            PartyMember(character=load_character('varesa')),
            PartyMember(character=load_character('furina')),
        ],
    )
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    show(request, '施放空天疾护后')

    result = record_combat_events(request, [NightsoulBurstEvent(source_id='varesa')])
    request = apply_action_result(request, result)
    show(request, '触发夜魂迸发后')

    request.action = ifa.cast_burst()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    show(request, '施放复合镇静域后')

    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('furina')),
            PartyMember(character=load_character('varesa')),
            PartyMember(character=load_character('ifa'), constellation=2, artifacts=artifacts),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='varesa'), ActionCommand(action='skill'),
            Swap(actor='ifa'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
            ActionCommand(action='skill_hold'), Wait(frames=60),
        ])],
    ))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
