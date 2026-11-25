"""Run with python -m examples.kinich. 显式动作中环绕射击积攒夜魂值、满 20 点施放迴猎贯鳞炮；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.kinich import actions as kinich

KINICH_ID, BENNETT_ID = 10000101, 10000032
TEAM = ('kinich', 'bennett', 'xilonen', 'nahida')


def party():
    return [PartyMember(character=load_character(key)) for key in TEAM]


def main():
    request = ActionRequest(action=kinich.cast_skill(), party=party())
    request = apply_action_result(request, calculate_action(request))
    for index in (1, 2, 1, 2):
        request = request.model_copy(update={'action': kinich.cast_loop_shot(index)})
        request = apply_action_result(request, calculate_action(request))
    state = request.character_states[KINICH_ID]
    print('四次环绕射击后夜魂值:', state.nightsoul, '（显式接口不推进时间产点与死角区）')
    state.nightsoul = 20
    request = request.model_copy(update={'action': kinich.cast_cannon()})
    result = calculate_action(request)
    print(f'迴猎贯鳞炮期望伤害 {result.damages[0].expected:.0f}')

    battle = simulate_battle(BattleRequest(
        party=party(), damage_mode='expected', active_index=3,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor=BENNETT_ID), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor=KINICH_ID), ActionCommand(action='burst'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(4)], ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(6)], Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
