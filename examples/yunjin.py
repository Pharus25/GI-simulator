"""云堇（yunjin）显式动作与按帧战斗示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.skills.bennett.actions import cast_normal_attack as bennett_normal
from gi_simulator.skills.yunjin import cast_burst, cast_skill


def main() -> None:
    yunjin = PartyMember(
        character=load_character('yunjin', level=90, ascension=6),
        constellation=6,
        weapon=load_weapon('primordialjadewingedspear'),
        artifacts=artifacts_from_stats(
            main_stats={'sands': 'defense_percent', 'goblet': 'defense_percent', 'circlet': 'defense_percent'},
            substats={'defense_percent': 30.0, 'energy_recharge': 30.0},
            sets={'huskofopulentdreams': 4},
        ),
    )
    bennett = PartyMember(
        character=load_character('bennett', level=90, ascension=6),
        constellation=5,
        weapon=load_weapon('skywardblade'),
        artifacts=artifacts_from_stats(
            main_stats={'sands': 'energy_recharge', 'goblet': 'pyro_damage_bonus', 'circlet': 'healing_bonus'},
            substats={'crit_rate': 100.0},
            sets={'noblesseoblige': 4},
        ),
    )

    # 1. 显式动作：旋云开相二段蓄力 + 破嶂见旌仪 + 队友普攻吃到飞云旗阵
    req = ActionRequest(party=[yunjin, bennett], caster_index=0, active_index=0, action=cast_skill(hold=2))
    skill_res = calculate_action(req)
    print(f'旋云开相二段蓄力伤害：{skill_res.damages[0].expected:.1f}')

    req = apply_action_result(req, skill_res).model_copy(update={'action': cast_burst()})
    burst_res = calculate_action(req)
    print(f'破嶂见旌仪爆发伤害：{burst_res.damages[0].expected:.1f}')

    req = apply_action_result(req, burst_res).model_copy(
        update={'caster_index': 1, 'active_index': 1, 'action': bennett_normal(1)}
    )
    na_res = calculate_action(req)
    print(f'班尼特普攻一段（含飞云旗阵）：{na_res.damages[0].expected:.1f}')

    # 2. 按帧战斗
    battle = simulate_battle(
        BattleRequest(
            party=[yunjin, bennett],
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='yunjin', action='skill[hold=2]'),
                        ActionCommand(actor='yunjin', action='burst'),
                        Swap(actor='bennett'),
                        ActionCommand(actor='bennett', action='normal'),
                        ActionCommand(actor='bennett', action='normal'),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总帧数：{battle.duration_frames}，总伤害：{battle.total_damage:.1f}')


if __name__ == '__main__':
    main()
