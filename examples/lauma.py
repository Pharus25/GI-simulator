"""Run with python -m examples.lauma. 显式动作由调用方提供草露数；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.lauma import actions as lauma
from gi_simulator.skills.lauma.models import LaumaInputs


def main():
    party = [PartyMember(character=load_character('lauma'), constellation=2),
             PartyMember(character=load_character('aino')), PartyMember(character=load_character('xingqiu'))]
    request = ActionRequest(action=lauma.cast_burst(), party=party)
    # 爆发获得 18 层苍色祷歌；长按消耗 3 枚草露（显式输入）获得月咏并立即转为苍色祷歌。
    request = apply_action_result(request, calculate_action(request))
    request.action = lauma.cast_skill_hold()
    request.character_inputs[10000119] = LaumaInputs(dew=3)
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('苍色祷歌:', request.character_states[10000119].hymns)

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='xingqiu'),
            ActionCommand(action='skill'), Swap(actor='aino'), ActionCommand(action='burst'), Wait(frames=600),
            Swap(actor='lauma'), ActionCommand(action='skill_hold'), Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
