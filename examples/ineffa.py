"""Run with python -m examples.ineffa. 显式动作由调用方提供雷暴云状态；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.ineffa import actions as ineffa


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate'),
        substats={'crit_rate': 25, 'crit_damage': 60, 'attack_percent': 30}, sets={})
    party = [PartyMember(character=load_character('ineffa'), constellation=1, artifacts=artifacts),
             PartyMember(character=load_character('xingqiu'))]
    request = ActionRequest(action=ineffa.cast_skill(), party=party)
    # 战技：展开护盾（一命开启载流复合）并召唤薇尔琪塔。
    request = apply_action_result(request, calculate_action(request))
    # 显式接口：调用方确认附近存在月感电雷暴云，放电追加一次直接月感电（突破一）。
    request.character_states[10000116].thundercloud = True
    request.action = ineffa.cast_birgitta_discharge()
    result = calculate_action(request, print_buffs=True)
    print('追加:', [f.skill.name for f in result.followups])

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'ineffa': {'energy': 60}}, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='xingqiu'),
            ActionCommand(action='skill'), Wait(frames=900),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
