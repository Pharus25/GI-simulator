"""多莉：显式动作与按帧战斗最小示例。"""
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
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.dori import CHARACTER_ID, DoriInputs, cast_burst, cast_skill


def main():
    dori = PartyMember(character=load_character("dori", level=90, ascension=6), constellation=6)
    # 1. 显式动作：六命施放战技后获得雷元素附魔，普攻变为雷伤并触发售后服务弹与突破四回能
    req_e = ActionRequest(
        party=[dori],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        character_inputs={CHARACTER_ID: DoriInputs(after_sales_hits=3, trigger_a4=True)},
    )
    res_e = calculate_action(req_e)
    req_n1 = apply_action_result(req_e, res_e).model_copy(
        update={"action": SkillAction(character_key="dori", character_id=CHARACTER_ID, key="normal_attack_1")}
    )
    res_n1 = calculate_action(req_n1)
    print(
        f"战技总段数：{len(res_e.damages)}，"
        f"突破四回能：{sum(e.amount for e in res_e.energy_events):.1f}，"
        f"附魔后一段普攻（雷）期望伤害：{res_n1.damages[0].expected:.1f}"
    )

    # 2. 按帧战斗：纳西妲 + 菲谢尔 + 多莉（超激化）
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character("nahida", level=90, ascension=6), constellation=0),
                PartyMember(character=load_character("fischl", level=90, ascension=6), constellation=6),
                dori,
            ],
            equipment_states={"dori": {"energy": 80}, "nahida": {"energy": 50}, "fischl": {"energy": 60}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action="skill"),
                        Swap(actor="dori"),
                        ActionCommand(action="burst"),
                        ActionCommand(action="skill"),
                        ActionCommand(action="normal"),
                        ActionCommand(action="normal"),
                        Swap(actor="fischl"),
                        ActionCommand(action="skill"),
                        Wait(frames=300),
                    ]
                )
            ],
            damage_mode="expected",
            log_mode="attacks",
            seed=1,
        )
    )
    print(f"按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
