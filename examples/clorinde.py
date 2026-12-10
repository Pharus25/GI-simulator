"""Run with python -m examples.clorinde. 显式动作需先初始化生命值（生命之契记在生命值状态中）；最后一段用按帧战斗自动调度激化队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.engine.health import initialize_health
from gi_simulator.skills.clorinde import actions as clorinde

TEAM = ('fischl', 'nahida', 'baizhu')
ID = 10000098


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('clorinde'), constellation=cons, artifacts=artifacts,
                        weapon=load_weapon('absolution')),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def step(request, action):
    request = request.model_copy(update={'action': action})
    result = calculate_action(request)
    return apply_action_result(request, result), result


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 30, 'crit_rate': 30, 'crit_damage': 60}, sets={'fragmentofharmonicwhimsy': 4})
    request = initialize_health(ActionRequest(action=clorinde.cast('skill'), party=party(artifacts)))
    request, _ = step(request, clorinde.cast('skill'))
    for index in (1, 2, 3):
        request, shot = step(request, clorinde.cast(f'vigil_normal_attack_{index}'))
        print(f'驰猎 {index}:', round(shot.damages[0].expected), f'生命之契 {request.health_states[ID].bond_ratio:.0%}')
    request, impale = step(request, clorinde.cast('impale'))
    print('贯夜·契令:', [round(d.expected) for d in impale.damages],
          f'治疗后生命之契 {request.health_states[ID].bond_ratio:.0%}')

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='fischl'), ActionCommand(action='skill'),
            Swap(actor='baizhu'), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor='nahida'), ActionCommand(action='burst'), Swap(actor='clorinde'),
            ActionCommand(action='burst'), ActionCommand(action='skill'),
            *[ActionCommand(action=a) for a in ('normal',) * 3 + ('skill',)] * 4, Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '', round(battle.total_damage))
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
