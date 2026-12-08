"""北斗：单步显式规则与按帧战斗最小示例。"""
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
    load_weapon,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.skills.beidou import CHARACTER_ID, cast_burst, cast_normal_attack, cast_skill


def main():
    beidou = PartyMember(
        character=load_character("beidou", level=90, ascension=6),
        constellation=6,
        weapon=load_weapon("wolfsgravestone"),
    )
    sucrose = PartyMember(character=load_character("sucrose", level=90, ascension=6), constellation=6)

    # 1. 单步显式：满反捉浪（触发突破四） + 斫雷（一命护盾 + 六命减抗） + 队友普攻触发闪雷
    req = ActionRequest(party=[beidou, sucrose], caster_index=0, active_index=0, action=cast_skill(counter=2))
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={"action": cast_burst()}))
    req = apply_action_result(req, res_q)

    na_req = req.model_copy(update={"action": cast_normal_attack(1)})
    res_na = calculate_action(na_req)
    bolt_req = make_followup_request(apply_action_result(na_req, res_na), res_na.followups[0])
    res_bolt = calculate_action(bolt_req)

    print(
        f"满反捉浪：{res_e.damages[0].expected:.1f}，斫雷初段：{res_q.damages[0].expected:.1f}，"
        f"普攻一段（含突破四）：{res_na.damages[0].expected:.1f}，闪雷：{res_bolt.damages[0].expected:.1f}"
    )

    # 2. 按帧战斗：北斗满反开大后切砂糖站场普攻触发闪雷
    battle = simulate_battle(
        BattleRequest(
            party=[beidou, sucrose],
            equipment_states={"beidou": {"energy": 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="beidou", action="skill[counter=2]"),
                        ActionCommand(actor="beidou", action="burst"),
                        ActionCommand(actor="beidou", action="normal"),
                        ActionCommand(actor="beidou", action="normal"),
                        Swap(actor="sucrose"),
                        ActionCommand(actor="sucrose", action="normal"),
                        ActionCommand(actor="sucrose", action="normal"),
                        ActionCommand(actor="sucrose", action="normal"),
                        ActionCommand(actor="sucrose", action="normal"),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    print(f"按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
