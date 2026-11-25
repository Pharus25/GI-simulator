"""Run with python -m examples.navia. 显式动作中裂晶弹片决定玫瑰晶弹的枚数；最后一段用按帧战斗自动调度（含晶片拾取）。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, PickUpCrystallize,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.navia import actions as navia
from gi_simulator.skills.navia.models import NaviaState

NAVIA_ID, XIANGLING_ID, BENNETT_ID, ZHONGLI_ID = 10000091, 10000023, 10000032, 10000030
TEAM = ('navia', 'xiangling', 'bennett', 'zhongli')


def party():
    return [PartyMember(character=load_character(key)) for key in TEAM]


def main():
    for shrapnel in (0, 3, 6):
        request = ActionRequest(action=navia.cast_skill(), party=party(),
                                character_states={NAVIA_ID: NaviaState(shrapnel=shrapnel)})
        result = calculate_action(request)
        request = apply_action_result(request, result)
        print(f'{shrapnel} 枚裂晶弹片:', result.damages[0].breakdown.skill_multiplier,
              f'期望伤害 {result.damages[0].expected:.0f}',
              '突破一窗口:', request.character_states[NAVIA_ID].a1)

    battle = simulate_battle(BattleRequest(
        party=party(), damage_mode='expected', active_index=3,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold'),
            Swap(actor=NAVIA_ID), ActionCommand(action='burst'),
            Swap(actor=XIANGLING_ID), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor=BENNETT_ID), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor=NAVIA_ID), PickUpCrystallize(), ActionCommand(action='skill_hold'),
            *[ActionCommand(action='normal') for _ in range(4)], ActionCommand(action='skill_hold'),
            *[ActionCommand(action='normal') for _ in range(4)], Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:10]:
        print(f'  {name}: {amount:.0f}')
    picks = [x['frame'] for x in battle.reaction_outputs if x['kind'] == 'crystallize_pickup']
    print('拾取晶片帧:', picks)


if __name__ == '__main__':
    main()
