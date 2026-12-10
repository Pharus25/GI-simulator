"""Run with python -m examples.sangonomiyakokomi. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.kokomi import actions as kokomi
from gi_simulator.skills.kokomi.mechanics import leave_field


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hydro_damage_bonus', circlet='healing_bonus'),
        substats={'hp_percent': 30, 'energy_recharge': 20}, sets={})
    request = ActionRequest(action=kokomi.cast_skill(), party=[
        PartyMember(character=load_character('sangonomiyakokomi'), constellation=0, artifacts=artifacts),
        PartyMember(character=load_character('xingqiu')),
    ])
    # 海月之誓：立即伤害与治疗，化海月作为持续效果（锁定面板）。
    request = apply_action_result(request, calculate_action(request))
    # 海人化羽：生命值上限倍率伤害，突破一重置化海月；仪来羽衣期间普攻追加伤害并治疗全队。
    request.action = kokomi.cast_burst()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    request.action = kokomi.cast_normal_attack(1)
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('命中治疗:', {h.target_id: round(h.healing.amount) for h in result.healings})

    # 显式接口：调用方在退场时解除仪来羽衣。
    leave_field(request)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('sangonomiyakokomi'), constellation=1, artifacts=artifacts),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'sangonomiyakokomi': {'energy': 70}}, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'),
            *[ActionCommand(action='normal') for _ in range(9)], Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
