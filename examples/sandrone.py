"""Run with python -m examples.sandrone. 显式动作由调用方提供辉映与时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.sandrone import actions as sandrone
from gi_simulator.skills.sandrone.mechanics import cool_fagio

SANDRONE_ID = 10000133


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 40, 'crit_rate': 40, 'crit_damage': 40}, sets={})
    request = ActionRequest(action=sandrone.cast_charged_attack(), party=[
        PartyMember(character=load_character('sandrone'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('kaedeharakazuha')),
    ])
    # 调用方确认桑多涅处于辉映·星扩散：冷凝射线转为星扩散伤害，二命暴伤逐次叠加。
    request = apply_action_result(request, calculate_action(request))
    request.character_states[SANDRONE_ID].radiance = 'stellar_swirl'
    request.action = sandrone.cast_charged_attack()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('解算功率:', request.character_states[SANDRONE_ID].power)
    request = cool_fagio(request, 2)  # 调用方推进两秒
    request.action = sandrone.cast_skill()  # 功率超过 50：第二枚棱晶弹 400%
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('改进战术:', request.character_states[SANDRONE_ID].tactics)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('sandrone'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('kaedeharakazuha')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'), Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'),
            ActionCommand(action='high_plunge'), Swap(actor='sandrone'), ActionCommand(action='charged_attack'),
            ActionCommand(action='skill'), ActionCommand(action='burst'), Wait(frames=200),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
