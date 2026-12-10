"""安柏：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.amber import CHARACTER_ID, cast_burst, cast_charged_attack, cast_skill


def main():
    amber = PartyMember(character=load_character('amber', level=90, ascension=6), constellation=6)
    bennett = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=5)

    # 1. 单步显式：满蓄力瞄准射击命中弱点（一命二连射 + 突破四攻击力）与箭雨（突破一暴击 + 六命全队攻击力）
    req = ActionRequest(
        party=[amber, bennett],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=1, weakspot=1),
    )
    res_ca = calculate_action(req)
    req = apply_action_result(req, res_ca)
    state = req.character_states[CHARACTER_ID]

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    print(
        f'满蓄力瞄准（主箭+C1）：{sum(d.expected for d in res_ca.damages):.1f}（A4 激活={state.a4_active}），'
        f'箭雨 18 段总伤：{sum(d.expected for d in res_q.damages):.1f}（C6 激活={req.character_states[CHARACTER_ID].c6_active}）'
    )

    # 2. 按帧战斗：战技召唤兔兔伯爵 + 爆发 + 满蓄力手动引爆
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('amber'), constellation=6),
                PartyMember(character=load_character('bennett'), constellation=5),
            ],
            equipment_states={
                'amber': {'energy': 40},
                'bennett': {'energy': 60},
            },
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='amber', action=cast_skill()),
                        ActionCommand(actor='amber', action=cast_burst()),
                        ActionCommand(actor='amber', action=cast_charged_attack(hold=1, bunny=1)),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
