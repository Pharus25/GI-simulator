"""Run with python -m examples.arlecchino. 显式动作需先初始化生命值（生命之契记在生命值状态中）；最后一段用按帧战斗自动调度蒸发队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.engine.health import initialize_health
from gi_simulator.skills.arlecchino import actions as arlecchino

TEAM = ('yelan', 'bennett', 'kaedeharakazuha')
ID = 10000096


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('arlecchino'), constellation=cons, artifacts=artifacts,
                        weapon=load_weapon('crimsonmoonssemblance')),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def step(request, action):
    request = request.model_copy(update={'action': action})
    result = calculate_action(request)
    return apply_action_result(request, result), result


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 30, 'crit_rate': 20, 'crit_damage': 60}, sets={'fragmentofharmonicwhimsy': 4})
    request = initialize_health(ActionRequest(action=arlecchino.cast_skill(), party=party(artifacts)))
    request, skill = step(request, arlecchino.cast_skill())
    print('万相化灰:', [round(d.expected) for d in skill.damages], '血偿勒令:', request.character_states[ID].directive)
    # 重击回收血偿勒令（65% 生命之契），赤月之形再赋予 25%。
    request, charged = step(request, arlecchino.cast_charged_attack())
    print(f'重击后生命之契: {request.health_states[ID].bond_ratio:.0%}')
    request, normal = step(request, arlecchino.cast_normal_attack(1))
    print('红死之宴普攻一段:', round(normal.damages[0].expected),
          f'剩余生命之契: {request.health_states[ID].bond_ratio:.0%}')
    request, burst = step(request, arlecchino.cast_burst())
    print('厄月将升:', round(burst.damages[0].expected), '治疗量:', round(burst.healings[0].healing.amount),
          f'生命之契: {request.health_states[ID].bond_ratio:.0%}')

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), Swap(actor='bennett'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), Swap(actor='yelan'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), Swap(actor='arlecchino'),
            *[ActionCommand(action=a) for a in ('charged_attack', *('normal',) * 5) * 2], ActionCommand(action='burst'),
            Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
