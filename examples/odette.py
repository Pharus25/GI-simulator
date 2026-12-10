"""Run with python -m examples.odette. 显式动作由调用方提供辉映与时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.odette import actions as odette
from gi_simulator.skills.odette.mechanics import transfer_splendor

ODETTE_ID = 10000150


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 40, 'crit_rate': 20, 'crit_damage': 60}, sets={})
    request = ActionRequest(action=odette.cast_skill(), party=[
        PartyMember(character=load_character('odette'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('kaedeharakazuha')),
    ])
    request = apply_action_result(request, calculate_action(request))
    # 调用方确认队友刚触发星扩散：奥黛塔处于辉映·星扩散，破晓终奏的终奏改为星扩散伤害。
    request.character_states[ODETTE_ID].radiance = 'stellar_swirl'
    request.action = odette.cast_skill_recast()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('终奏:', result.damages[-1].breakdown.reaction.value, round(result.damages[-1].expected))
    request = transfer_splendor(request, 2)  # 奥黛塔在后台两秒，向队友转移华彩
    s = request.character_states[ODETTE_ID]
    print('华彩：自己', s.splendor_self, '队友', s.splendor_others)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('odette'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('kaedeharakazuha')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'),
            ActionCommand(action='high_plunge'), Swap(actor='odette'), ActionCommand(action='skill'),
            Swap(actor='xingqiu'), ActionCommand(action='skill'), Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
