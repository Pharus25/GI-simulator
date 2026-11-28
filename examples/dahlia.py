"""Run with python -m examples.dahlia. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.dahlia import actions as dahlia
from gi_simulator.skills.dahlia.mechanics import expire_dahlia

DAHLIA_ID = 10000115


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
        substats={'hp_percent': 30, 'energy_recharge': 30}, sets={})
    party = [PartyMember(character=load_character('dahlia'), artifacts=artifacts, constellation=2),
             PartyMember(character=load_character('xingqiu'))]
    # 纯耀的祷咏：水元素伤害；显式接口在施放时一并给予西风之眷与圣眷护盾。
    request = ActionRequest(action=dahlia.cast_burst(), party=party, active_index=1)
    result = calculate_action(request)
    request = apply_action_result(request, result)
    state = request.character_states[DAHLIA_ID]
    print('爆发伤害:', round(result.damages[0].expected), '西风之眷:', state.favor, '护盾:', state.shield_active)
    # 显式接口不推进时间：由调用方在到期时刻结束西风之眷。
    request = expire_dahlia(request, 'favor')

    # 按帧战斗：行秋普攻积攒祝颂；受到足以击破护盾的伤害后，26 帧后消耗祝颂重新唤出护盾（二命提升护盾强效）。
    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='xingqiu'),
            *[ActionCommand(action='normal') for _ in range(4)],
            ActionCommand(action='normal', incoming_damage=1e6), Wait(frames=60),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for log in battle.logs:
        if log.kind in ('shield', 'shield_end'):
            print(f'  第 {log.frame} 帧 {log.kind}:', log.details.get('reason') or round(log.details['absorption']))
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
