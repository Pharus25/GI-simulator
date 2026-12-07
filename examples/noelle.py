"""诺艾尔：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.noelle import CHARACTER_ID, DEFINITION as noelle_def, cast_burst, cast_charged_attack, cast_skill
from gi_simulator.skills.noelle.mechanics import expire_shield


def main():
    noelle = PartyMember(character=load_character("noelle", level=90, ascension=6), constellation=6)
    bennett = PartyMember(character=load_character("bennett", level=90, ascension=6), constellation=6)

    # 1. 单步显式：护心铠 + 大扫除（防御力转攻击力、岩元素附魔不被班尼特六命覆盖）+ 四命护心铠爆炸
    req = ActionRequest(party=[noelle, bennett], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={"action": cast_burst()}))
    req = apply_action_result(req, res_q)
    state = req.character_states[CHARACTER_ID]

    res_ca = calculate_action(req.model_copy(update={"action": cast_charged_attack()}))
    expire_shield(req)
    res_c4 = calculate_action(req.model_copy(update={"action": noelle_def.action("c4_shield_explode")}))

    print(
        f"护心铠伤害：{res_e.damages[0].expected:.1f}，大扫除转化攻击力：+{state.burst_flat_attack:.1f}，"
        f"重击两段总伤：{sum(d.expected for d in res_ca.damages):.1f}，"
        f"四命爆炸：{res_c4.damages[0].expected:.1f}"
    )

    # 2. 按帧战斗：开盾开大接四段普攻与重击，等待护心铠到期触发四命爆炸
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character("noelle"), constellation=6),
                PartyMember(character=load_character("bennett"), constellation=6),
            ],
            equipment_states={"noelle": {"energy": 60}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="noelle", action="skill"),
                        ActionCommand(actor="noelle", action="burst"),
                        ActionCommand(actor="noelle", action="normal"),
                        ActionCommand(actor="noelle", action="normal"),
                        ActionCommand(actor="noelle", action="normal"),
                        ActionCommand(actor="noelle", action="normal"),
                        ActionCommand(actor="noelle", action="charged_attack"),
                        Wait(frames=720),
                    ]
                )
            ],
        )
    )
    print(f"按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
