"""迪希雅：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.dehya import DEFINITION, cast_burst, cast_skill


def main():
    dehya = PartyMember(character=load_character('dehya', level=90, ascension=6), constellation=0)

    # 1. 单步显式：施放熔铁流狱产生净焰剑狱，再普攻触发协同攻击与剑域炽焰重放
    req_e = ActionRequest(party=[dehya], caster_index=0, active_index=0, action=cast_skill(level=10))
    res_e = calculate_action(req_e)
    req_na = apply_action_result(req_e, res_e).model_copy(
        update={'action': DEFINITION.action('normal_attack_1', 10)}
    )
    res_na = calculate_action(req_na)
    req_e2 = apply_action_result(req_na, res_na).model_copy(update={'action': cast_skill(level=10)})
    res_e2 = calculate_action(req_e2)
    print(
        f'净焰昂藏（期望）：{res_e.damages[0].expected:.1f}，'
        f'普攻触发协同：{len(res_na.followups)} 次，'
        f'剑域炽焰（期望）：{res_e2.damages[0].expected:.1f}'
    )

    # 2. 单步显式：施放炎啸狮子咬
    req_q = apply_action_result(req_e2, res_e2).model_copy(update={'action': cast_burst(level=10)})
    res_q = calculate_action(req_q)
    print(f'炽鬃拳首段（期望）：{res_q.damages[0].expected:.1f}')

    # 3. 按帧战斗：迪希雅 + 班尼特 + 香菱 + 枫原万叶
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('dehya'), constellation=0),
                PartyMember(character=load_character('bennett'), constellation=6),
                PartyMember(character=load_character('xiangling'), constellation=6),
                PartyMember(character=load_character('kaedeharakazuha'), constellation=0),
            ],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='skill'),
                        Swap(actor='bennett'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        Swap(actor='xiangling'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        Swap(actor='kaedeharakazuha'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='high_plunge'),
                        ActionCommand(action='burst'),
                        Swap(actor='dehya'),
                        ActionCommand(action='burst'),
                        *(ActionCommand(action='normal') for _ in range(9)),
                        ActionCommand(action='skill'),
                        ActionCommand(action='skill'),
                        Wait(frames=120),
                    ]
                )
            ],
            damage_mode='expected',
            log_mode='full',
            seed=1,
        )
    )
    print(
        f'按帧战斗完成：{battle.completed}，'
        f'总伤害（期望）：{battle.total_damage:.1f}，'
        f'总帧数：{battle.duration_frames}'
    )


if __name__ == '__main__':
    main()
