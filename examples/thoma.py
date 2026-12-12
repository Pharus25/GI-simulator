"""Run with PYTHONPATH=src python -m examples.thoma. 演示托马显式动作护盾叠加与按帧战斗炽火崩破。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.catalog.characters import THOMA
from gi_simulator.skills.thoma import actions as thoma


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
        substats={'hp_percent': 30, 'energy_recharge': 30}, sets={'emblemofseveredfate': 4},
    )
    party = [
        PartyMember(character=load_character('thoma'), artifacts=artifacts, constellation=6),
        PartyMember(character=load_character('yoimiya')),
    ]

    # 显式动作：战技唤出烈烧佑命护盾，爆发开启炽火大铠（四命恢复 15 点能量）。
    request = ActionRequest(action=thoma.cast_skill(), party=party)
    skill_result = calculate_action(request)
    request = apply_action_result(request, skill_result)
    state = request.character_states[THOMA.character_id]
    print('战技伤害:', round(skill_result.damages[0].expected),
          '护盾吸收量:', round(state.shield_absorption),
          '甲衣交叠层数:', state.a1_stacks)

    request = request.model_copy(update={'action': thoma.cast_burst()})
    burst_result = calculate_action(request)
    request = apply_action_result(request, burst_result)
    print('爆发伤害:', round(burst_result.damages[0].expected),
          '四命回能:', [e.amount for e in burst_result.energy_events])

    # 按帧战斗：托马 E Q 后切宵宫普攻触发炽火崩破，护盾吸收量逐次叠加。
    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='yoimiya'),
            *[ActionCommand(action='normal') for _ in range(5)],
            Wait(frames=60),
        ])],
    ))
    print('按帧战斗:', battle.completed, battle.error or '')
    for log in battle.logs:
        if log.kind == 'shield':
            print(f'  第 {log.frame} 帧烈烧佑命护盾: 吸收量 {log.details["absorption"]:.0f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
