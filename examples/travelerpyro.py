"""Run with python -m examples.travelerpyro. 展示旅行者（火）显式动作与按帧战斗用法。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.traveler_pyro import actions as travelerpyro


def main() -> None:
    traveler = load_character('travelerpyro')
    member = PartyMember(
        character=traveler,
        constellation=6,
        variant='lumine',
    )

    req = ActionRequest(party=[member], action=travelerpyro.cast_skill_hold(level=10), active_index=0)
    res_hold = calculate_action(req)
    req2 = apply_action_result(req, res_hold).model_copy(update={'action': travelerpyro.cast_burst(level=10)})
    res_burst = calculate_action(req2)
    print(
        f'显式长按战技期望: {res_hold.damages[0].expected:.1f}, '
        f'爆发期望: {res_burst.damages[0].expected:.1f}'
    )

    battle = simulate_battle(
        BattleRequest(
            party=[member],
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='travelerpyro', action='skill'),
                        ActionCommand(actor='travelerpyro', action='burst'),
                        ActionCommand(actor='travelerpyro', action='normal'),
                        ActionCommand(actor='travelerpyro', action='normal'),
                        ActionCommand(actor='travelerpyro', action='charged_attack'),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')


if __name__ == '__main__':
    main()
