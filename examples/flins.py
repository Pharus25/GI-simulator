"""Run with python -m examples.flins. 显式动作由调用方提供雷暴云状态；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.flins import actions as flins


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate'),
        substats={'crit_rate': 25, 'crit_damage': 60, 'attack_percent': 30}, sets={})
    party = [PartyMember(character=load_character('flins'), constellation=0, artifacts=artifacts),
             PartyMember(character=load_character('ineffa')), PartyMember(character=load_character('xingqiu'))]
    request = ActionRequest(action=flins.cast_skill(), party=party)
    # 幽焰显迹：普攻转为按战技等级计算的雷元素伤害；北国枪阵后元素爆发替换为雷霆交响。
    for action in (flins.cast_skill(), flins.cast_normal(1, flame=True), flins.cast_spearstorm()):
        request.action = action
        request = apply_action_result(request, calculate_action(request))
    # 伊涅芙同队为满辉；调用方确认附近存在雷暴云，雷霆交响额外造成一次伤害。
    request.character_states[10000120].thundercloud = True
    request.action = flins.cast_symphony()
    result = calculate_action(request)
    print('雷霆交响:', [round(d.expected) for d in result.damages])

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='ineffa'), ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
            Swap(actor='flins'), ActionCommand(action='skill'), ActionCommand(action='normal'),
            ActionCommand(action='skill'), ActionCommand(action='burst'), Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
