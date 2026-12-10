"""Run with python -m examples.yaemiko. 显式动作逐次创造杀生樱、结算落雷与天狐霆雷；最后一段用按帧战斗自动调度激化队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.yaemiko import actions as yae

TEAM = ('fischl', 'nahida', 'kaedeharakazuha')
ID = 10000058


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('yaemiko'), constellation=cons, artifacts=artifacts,
                        weapon=load_weapon('kagurasverity')),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def step(request, action):
    request = request.model_copy(update={'action': action})
    result = calculate_action(request)
    return apply_action_result(request, result), result


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 30, 'crit_rate': 30, 'crit_damage': 60, 'elemental_mastery': 40},
        sets={'goldentroupe': 4})
    request = ActionRequest(action=yae.cast('skill'), party=party(artifacts))
    for count in (1, 2, 3):
        request, _ = step(request, yae.cast('skill'))
        request, tick = step(request, yae.cast('sakura_tick'))
        print(f'{count} 株杀生樱时的落雷:', round(tick.damages[0].expected))
    request, burst = step(request, yae.cast('burst'))
    print('天狐显真与霆雷:', [round(d.expected) for d in burst.damages])

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='skill'), ActionCommand(action='skill'),
            Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='fischl'), ActionCommand(action='skill'),
            Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'), ActionCommand(action='high_plunge'),
            ActionCommand(action='burst'), Swap(actor='nahida'), ActionCommand(action='burst'),
            Swap(actor='yaemiko'), ActionCommand(action='burst'), ActionCommand(action='skill'),
            ActionCommand(action='skill'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(6)], Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '', round(battle.total_damage))
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
