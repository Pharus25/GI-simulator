"""Run with python -m examples.raidenshogun. 雷国家队的按帧战斗；显式动作演示愿力与梦想一心。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.raidenshogun import actions as raiden
from gi_simulator.skills.xingqiu import actions as xingqiu


def main():
    party = [PartyMember(character=load_character(k), constellation=0)
             for k in ('raidenshogun', 'xiangling', 'xingqiu', 'bennett')]
    request = ActionRequest(action=xingqiu.cast_burst(), party=party, caster_index=2, active_index=2)
    # 其他角色施放元素爆发时按能量上限积攒愿力；梦想一刀消耗全部愿力。
    request = apply_action_result(request, calculate_action(request))
    request = request.model_copy(update={'action': raiden.cast_burst(), 'caster_index': 0, 'active_index': 0})
    calculate_action(request, print_buffs=True)

    steps = [ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
             ActionCommand(action='burst'), Swap(actor='bennett'), ActionCommand(action='burst'),
             ActionCommand(action='skill'), Swap(actor='xiangling'), ActionCommand(action='burst'),
             ActionCommand(action='skill'), Swap(actor='raidenshogun'), ActionCommand(action='burst'),
             *[ActionCommand(action='normal') for _ in range(5)], ActionCommand(action='charged_attack'),
             Wait(frames=300)]
    battle = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=steps)]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:10]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
