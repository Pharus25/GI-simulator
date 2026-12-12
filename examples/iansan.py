"""伊安珊示例：显式动作与按帧战斗演示。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.iansan.actions import (
    cast_burst,
    cast_skill,
    cast_swift_stormflight,
)


def main() -> None:
    explicit_party = [
        PartyMember(character=load_character("iansan", level=90, ascension=6), constellation=0),
        PartyMember(character=load_character("varesa", level=90, ascension=6), constellation=0),
    ]

    # 1. 显式动作：战技 -> 雷霆飞缒 -> 爆发（开启夜魂加持与动能标示）
    req = ActionRequest(party=explicit_party, action=cast_skill())
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill).model_copy(update={"action": cast_swift_stormflight()})
    res_swift = calculate_action(req)
    req = apply_action_result(req, res_swift).model_copy(update={"action": cast_burst()})
    res_burst = calculate_action(req)
    req = apply_action_result(req, res_burst)
    explicit_total = sum(d.expected for r in (res_skill, res_swift, res_burst) for d in r.damages)
    print(f"Explicit E + Swift + Q: {explicit_total:.1f}, burst_atk_bonus={req.character_states[10000110].burst_atk_bonus if 10000110 in req.character_states else 0:.1f}")

    # 2. 按帧战斗：E -> N(转雷霆飞缒) -> Q -> 切瓦雷莎输出
    battle = BattleRequest(
        party=[
            {"character": "iansan", "constellation": 0, "weapon": {"key": "calamityqueller", "refinement": 1}},
            {"character": "varesa", "constellation": 0, "weapon": {"key": "kagurasverity", "refinement": 1}},
        ],
        damage_mode="expected",
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="burst"),
                    Swap(actor="varesa"),
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                ]
            )
        ],
    )
    result = simulate_battle(battle)
    assert result.completed, result.error
    print(f"Battle {result.duration_frames} frames, total={result.total_damage:.1f}, dps={result.dps:.1f}")


if __name__ == "__main__":
    main()
