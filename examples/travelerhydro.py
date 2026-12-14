"""旅行者（水）示例：展示长按战技（充盈、源水之滴）、冲刺拾取、四命护盾与爆发。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.health import initialize_health
from gi_simulator.skills.traveler_hydro.actions import cast_burst, cast_skill_hold


def main() -> None:
    traveler = load_character('travelerhydro', level=90, ascension=6)
    party = [PartyMember(character=traveler, constellation=6, variant='lumine')]

    # 1. 显式动作示例：长按战技（6 枚露滴）+ 爆发
    req = initialize_health(ActionRequest(party=party, action=cast_skill_hold(hold_ticks=6)))
    res_skill = calculate_action(req)
    print(f'显式长按战技总伤害: {sum(d.expected for d in res_skill.damages):.1f}, 段数: {len(res_skill.damages)}')

    req_burst = ActionRequest(party=party, action=cast_burst())
    res_burst = calculate_action(req_burst)
    print(f'显式爆发总伤害: {sum(d.expected for d in res_burst.damages):.1f}, 段数: {len(res_burst.damages)}')

    # 2. 按帧战斗示例：长按战技 -> 冲刺拾取源水之滴 -> 爆发
    battle_res = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            rotations=[
                Rotation(
                    name='hydro_traveler_demo',
                    steps=[
                        ActionCommand(actor=703, action='skill_hold[hold_ticks=10]'),
                        ActionCommand(actor=703, action='dash[pickup_droplets=3]'),
                        ActionCommand(actor=703, action='burst'),
                    ],
                )
            ],
        )
    )
    print(f'按帧战斗总时长: {battle_res.duration_frames} 帧, 总伤害: {battle_res.total_damage:.1f}')


if __name__ == '__main__':
    main()
