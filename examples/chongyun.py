"""重云：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.chongyun import (
    CHARACTER_ID,
    ChongyunInputs,
    cast_a4_blade,
    cast_burst,
    cast_normal_attack,
    cast_skill,
)


def main():
    chongyun = PartyMember(
        character=load_character("chongyun", level=90, ascension=6),
        constellation=6,
        weapon=load_weapon("wolfsgravestone"),
    )
    xiangling = PartyMember(
        character=load_character("xiangling", level=90, ascension=6),
        constellation=6,
        weapon=load_weapon("thecatch"),
    )

    # 1. 单步显式：战技展开冰附魔领域 + 普攻第四段（附魔冰伤 + 一命三道冰刃） + 追冰剑诀（减冰抗） + 六命四柄灵刃爆发
    req = ActionRequest(party=[chongyun, xiangling], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    na4_req = req.model_copy(update={"action": cast_normal_attack(4)})
    res_na4 = calculate_action(na4_req)
    blade_req = make_followup_request(apply_action_result(na4_req, res_na4), res_na4.followups[0])
    res_c1 = calculate_action(blade_req)

    req = apply_action_result(req, res_na4)
    res_a4 = calculate_action(req.model_copy(update={"action": cast_a4_blade()}))
    req = apply_action_result(req, res_a4)

    q_req = req.model_copy(
        update={
            "action": cast_burst(),
            "character_inputs": {CHARACTER_ID: ChongyunInputs(enemy_lower_hp_ratio=True)},
        }
    )
    res_q = calculate_action(q_req)

    print(
        f"战技初段：{res_e.damages[0].expected:.1f}，"
        f"普攻四段（冰附魔）：{res_na4.damages[0].expected:.1f}，"
        f"一命冰刃（单道）：{res_c1.damages[0].expected:.1f}，"
        f"追冰剑诀：{res_a4.damages[0].expected:.1f}，"
        f"六命爆发（{len(res_q.damages)} 柄总计）：{sum(d.expected for d in res_q.damages):.1f}"
    )

    # 2. 按帧战斗：重云开领域切香菱冰附魔普攻再切回重云爆发与连招
    battle = simulate_battle(
        BattleRequest(
            party=[chongyun, xiangling],
            equipment_states={"chongyun": {"energy": 40}, "xiangling": {"energy": 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="chongyun", action="skill"),
                        Swap(actor="xiangling"),
                        ActionCommand(actor="xiangling", action="burst"),
                        ActionCommand(actor="xiangling", action="normal"),
                        ActionCommand(actor="xiangling", action="normal"),
                        Swap(actor="chongyun"),
                        ActionCommand(actor="chongyun", action="burst"),
                        ActionCommand(actor="chongyun", action="normal"),
                        ActionCommand(actor="chongyun", action="normal"),
                        ActionCommand(actor="chongyun", action="normal"),
                        ActionCommand(actor="chongyun", action="normal"),
                        Wait(frames=660),
                    ]
                )
            ],
        )
    )
    print(f"按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
