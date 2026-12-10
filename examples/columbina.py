"""Run with python -m examples.columbina. 显式接口由调用方选择引力干涉类型；最后一段用按帧战斗自动积攒引力值。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.columbina import actions as columbina


def main():
    party = [PartyMember(character=load_character('columbina'), constellation=1),
             PartyMember(character=load_character('ineffa')), PartyMember(character=load_character('flins')),
             PartyMember(character=load_character('aino'))]
    request = ActionRequest(action=columbina.cast_burst(), party=party)
    # 月之领域提升月曜反应伤害；调用方确认引力值已满，触发一次月感电类型的引力干涉。
    for action in (columbina.cast_burst(), columbina.cast_skill()):
        request.action = action
        request = apply_action_result(request, calculate_action(request))
    request.action = columbina.cast_interference('lc')
    print('引力干涉:', [round(d.expected) for d in calculate_action(request).damages])

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='ineffa'),
            ActionCommand(action='skill'), Swap(actor='aino'), ActionCommand(action='skill'), Swap(actor='flins'),
            ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal'),
            ActionCommand(action='normal'), Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:10]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
