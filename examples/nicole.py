"""Run with python -m examples.nicole. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.nicole import actions as nicole
from gi_simulator.skills.nicole.mechanics import expire_nicole

NICOLE_ID = 10000131


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate'),
        substats={'attack_percent': 30, 'energy_recharge': 30, 'crit_rate': 20}, sets={})
    party = [PartyMember(character=load_character('nicole'), artifacts=artifacts),
             PartyMember(character=load_character('xingqiu'))]
    request = ActionRequest(action=nicole.cast_skill(), party=party)
    # 圣言默示·未现之光：全队获得按尼可攻击力计算的虚己之赐；战技命中触发突破四，尼可自身升变。
    result = calculate_action(request)
    request = apply_action_result(request, result)
    state = request.character_states[NICOLE_ID]
    print('战技伤害:', round(result.damages[0].expected))
    print('虚己之赐攻击力:', round(state.kenosis_attack), '升变角色:', state.theosis)
    # 显式接口不推进时间：由调用方在到期时刻还原。
    request = expire_nicole(request, 'kenosis')
    request = expire_nicole(request, 'self_theosis')

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'nicole': {'energy': 60}}, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='xingqiu'),
            *[ActionCommand(action='normal') for _ in range(10)], Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
