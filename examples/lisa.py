"""丽莎：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.lisa import CHARACTER_ID, cast_burst, cast_skill, cast_skill_hold


def main():
    lisa_member = PartyMember(character=load_character("lisa", level=90, ascension=6), constellation=0)
    fischl_member = PartyMember(character=load_character("fischl", level=90, ascension=6), constellation=6)

    # 1. 单步显式：点按苍雷叠 1 层引雷 -> 重击（A1）叠至 2 层 -> 长按苍雷引爆
    req = ActionRequest(
        party=[lisa_member, fischl_member],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        hit_contexts=[HitContext(hit=True)],
    )
    res_press = calculate_action(req)
    req = apply_action_result(req, res_press)

    req = req.model_copy(update={"action": "charged_attack", "hit_contexts": [HitContext(hit=True)]})
    # 使用 ActionCommand / DEFINITION.action 构造重击
    from gi_simulator.skills.lisa.definition import DEFINITION
    req = req.model_copy(update={"action": DEFINITION.action("charged_attack"), "hit_contexts": [HitContext(hit=True)]})
    res_ca = calculate_action(req)
    req = apply_action_result(req, res_ca)

    stacks = req.character_states[CHARACTER_ID].conductive_stacks
    req = req.model_copy(update={"action": cast_skill_hold(), "hit_contexts": [HitContext(hit=True)]})
    res_hold = calculate_action(req)
    req = apply_action_result(req, res_hold)
    print(
        f"显式动作：点按 {res_press.damages[0].expected:.1f}，"
        f"重击后引雷 {stacks} 层，长按伤害 {res_hold.damages[0].expected:.1f}，"
        f"剩余引雷 {req.character_states[CHARACTER_ID].conductive_stacks} 层"
    )

    # 2. 按帧战斗：点按 -> 重击 -> 爆发（30 次放电 + A4 降防）-> 长按
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character("fischl"), constellation=6),
                PartyMember(character=load_character("lisa"), constellation=6),
            ],
            equipment_states={"lisa": {"energy": 80}},
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor="lisa"),
                        ActionCommand(actor="lisa", action=cast_burst()),
                        ActionCommand(actor="lisa", action=cast_skill_hold()),
                        Wait(frames=900),
                    ]
                )
            ],
        )
    )
    energy = battle.final_state["equipment"][str(CHARACTER_ID)]["energy"]
    print(f"按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}，丽莎结束能量：{energy:.1f}")


if __name__ == "__main__":
    main()
