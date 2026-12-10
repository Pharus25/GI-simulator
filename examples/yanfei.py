"""烟绯：单步显式规则与按帧战斗最小示例。"""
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
    load_weapon,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.skills.yanfei import cast_burst, cast_charged_attack, cast_normal_attack, cast_skill


def main():
    yanfei = PartyMember(
        character=load_character("yanfei", level=90, ascension=6),
        constellation=6,
        weapon=load_weapon("lostprayertothesacredwinds"),
    )
    zhongli = PartyMember(character=load_character("zhongli", level=90, ascension=6), constellation=0)

    # 1. 单步显式：战技叠满丹火印 -> 爆发开启灼灼 -> 4 层重击（触发突破一与突破四）
    req = ActionRequest(party=[yanfei, zhongli], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={"action": cast_burst()}))
    req = apply_action_result(req, res_q)

    ca_req = req.model_copy(update={"action": cast_charged_attack()})
    res_ca = calculate_action(ca_req)
    msg = f"战技：{res_e.damages[0].expected:.1f}，爆发：{res_q.damages[0].expected:.1f}，4 印重击：{res_ca.damages[0].expected:.1f}"
    if res_ca.followups:
        a4_req = make_followup_request(apply_action_result(ca_req, res_ca), res_ca.followups[0])
        res_a4 = calculate_action(a4_req)
        msg += f"，法兽灼眼：{res_a4.damages[0].expected:.1f}"
    print(msg)

    # 2. 按帧战斗：战技重击 + 爆发普攻重击循环
    battle = simulate_battle(
        BattleRequest(
            party=[yanfei, zhongli],
            equipment_states={"yanfei": {"energy": 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="yanfei", action="skill"),
                        ActionCommand(actor="yanfei", action="charged_attack"),
                        ActionCommand(actor="yanfei", action="burst"),
                        ActionCommand(actor="yanfei", action="normal"),
                        ActionCommand(actor="yanfei", action="normal"),
                        ActionCommand(actor="yanfei", action="charged_attack"),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    print(f"按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
