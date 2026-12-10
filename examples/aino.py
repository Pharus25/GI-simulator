"""Run with python -m examples.aino. 显式动作与按帧战斗；伊涅芙同队时队伍月兆为满辉。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.aino import actions as aino


def main():
    party = [PartyMember(character=load_character('aino'), constellation=6),
             PartyMember(character=load_character('ineffa')), PartyMember(character=load_character('xingqiu'))]
    request = ActionRequest(action=aino.cast_burst(), party=party)
    # 满辉：冷静一下鸭以 0.7 秒间隔发射水弹；突破四按元素精通追加伤害。
    request = apply_action_result(request, calculate_action(request))
    request.action = aino.cast_bullet(gleam=True)
    calculate_action(request, print_buffs=True)

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='ineffa'),
            ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'), Wait(frames=900),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
