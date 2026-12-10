"""Run with python -m examples.vesna. 显式动作由调用方提供辉映与时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.vesna import actions as vesna

VESNA_ID = 10000143


def step(request, action):
    request.action = action
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 40, 'crit_rate': 40, 'crit_damage': 40}, sets={})
    request = ActionRequest(action=vesna.cast_skill(), party=[
        PartyMember(character=load_character('vesna'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('shenhe')),
    ])
    # 进入巡风列装（二命获得满层整肃），普攻唤出风翎恢复剑气。
    request = step(request, vesna.cast_skill())
    for n in (1, 2, 3):
        request = step(request, vesna.cast_normal_attack(n))
    state = request.character_states[VESNA_ID]
    print('剑气:', state.essence, '整肃:', len(state.discipline))
    # 调用方确认薇斯纳处于辉映·星扩散：二阶翔风剑的灵剑转为星扩散伤害。
    state.radiance = 'stellar_swirl'
    request = step(request, vesna.cast_windborne())
    request = step(request, vesna.cast_windborne())
    print('翔风剑境界:', request.character_states[VESNA_ID].level)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('vesna'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('shenhe')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[
            Swap(actor='shenhe'), ActionCommand(action='skill'), Swap(actor='vesna'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal')] * 3, ActionCommand(action='skill'), ActionCommand(action='skill'),
            ActionCommand(action='burst'), ActionCommand(action='skill'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
