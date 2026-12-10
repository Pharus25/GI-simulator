"""Run with python -m examples.bennett. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.bennett import actions as bennett
from gi_simulator.skills.bennett.mechanics import expire_bennett

BENNETT_ID = 10000032


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='hp_percent', circlet='healing_bonus'),
        substats={'energy_recharge': 40, 'hp_percent': 20}, sets={})
    request = ActionRequest(action=bennett.cast_burst(), party=[
        PartyMember(character=load_character('bennett'), constellation=1, artifacts=artifacts),
        PartyMember(character=load_character('xingqiu')),
    ])
    # 美妙旅程：攻击力加成按班尼特施放时的基础攻击力计算，一命追加 20%。
    request = apply_action_result(request, calculate_action(request))
    print('领域攻击力加成:', round(request.character_states[BENNETT_ID].field_attack))
    # 显式接口：调用方在领域判定时刻运行一次判定（作用于当前场上角色）。
    request = request.model_copy(update={'active_index': 1, 'action': bennett.cast_field_tick()})
    result = calculate_action(request)
    request = apply_action_result(request, result)
    print('判定结果:', [(e.effect_id, e.target_index, e.duration) for e in result.applied_effects])
    request = expire_bennett(request, 'field')

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('bennett'), constellation=1, artifacts=artifacts),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'bennett': {'energy': 60}}, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'), ActionCommand(action='skill'), Swap(actor='xingqiu'),
            *[ActionCommand(action='normal') for _ in range(5)], Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
