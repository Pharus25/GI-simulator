"""瓦雷莎示例：显式动作与按帧战斗演示。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.varesa.actions import (
    cast_charged_attack,
    cast_high_plunge,
    cast_skill,
)


def main() -> None:
    explicit_party = [PartyMember(character=load_character("varesa", level=90, ascension=6), constellation=0)]

    # 1. 显式动作：战技 -> 快速重击 -> 高空下落（进入炽热激情）
    req = ActionRequest(party=explicit_party, action=cast_skill())
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill).model_copy(update={"action": cast_charged_attack()})
    res_ca = calculate_action(req)
    req = apply_action_result(req, res_ca).model_copy(update={"action": cast_high_plunge()})
    res_plunge = calculate_action(req)
    explicit_total = sum(d.expected for r in (res_skill, res_ca, res_plunge) for d in r.damages)
    print(f"Explicit Skill + CA + Plunge: {explicit_total:.1f}")

    # 2. 按帧战斗：E -> N(转快速重击) -> 高空下落 -> 免费E -> N(转快速重击) -> 炽热高空下落 -> 大火山崩落
    battle = BattleRequest(
        party=[{"character": "varesa", "constellation": 0, "weapon": {"key": "kagurasverity", "refinement": 1}}],
        damage_mode="expected",
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                    ActionCommand(action="burst"),
                ]
            )
        ],
    )
    result = simulate_battle(battle)
    assert result.completed, result.error
    print(f"Battle {result.duration_frames} frames, total={result.total_damage:.1f}, dps={result.dps:.1f}")


if __name__ == "__main__":
    main()
