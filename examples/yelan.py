"""Run with python -m examples.yelan. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.yelan import actions as yelan
from gi_simulator.skills.yelan.mechanics import advance_a4, expire_yelan
from gi_simulator.skills.skirk import actions as skirk

YELAN_ID = 10000060


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hydro_damage_bonus', circlet='crit_rate'),
        substats={'hp_percent': 20, 'crit_rate': 20, 'crit_damage': 80, 'energy_recharge': 30}, sets={})
    request = ActionRequest(action=yelan.cast_skill(), party=[
        PartyMember(character=load_character('yelan'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('skirk')),
    ])
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    request.action = yelan.cast_burst()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))

    # 切到丝柯克：调用方确认她开始普通攻击，触发一次协同攻击（二命追加一支水箭）。
    request = request.model_copy(update={'caster_index': 0, 'active_index': 1,
                                         'action': yelan.cast_exquisite_throw()})
    request = advance_a4(request, 4)  # 玄掷玲珑已存在四秒：场上角色增伤 15%
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    request = request.model_copy(update={'caster_index': 1, 'action': skirk.cast_normal_attack_1()})
    calculate_action(request, print_buffs=True)

    request = expire_yelan(request, 'burst')
    print('玄掷玲珑退场:', request.character_states[YELAN_ID].burst_active)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('yelan'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('skirk'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), ActionCommand(action='charged_attack'),
            Swap(actor='skirk'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(15)], Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
