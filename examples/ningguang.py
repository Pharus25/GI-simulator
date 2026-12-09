"""凝光：单步显式规则与按帧战斗最小示例。"""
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
    simulate_battle,
)
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.ningguang import (
    CHARACTER_ID,
    cast_burst,
    cast_charged_attack,
    cast_normal_attack,
    cast_skill,
)


def main():
    ning = PartyMember(
        character=load_character("ningguang", level=90, ascension=6),
        constellation=6,
        weapon=load_weapon("kagurasverity", level=90, ascension=6, refinement=1),
    )
    zhongli = PartyMember(
        character=load_character("zhongli", level=90, ascension=6),
        constellation=0,
        weapon=load_weapon("favoniuslance", level=90, ascension=6, refinement=5),
    )

    # 1. 显式接口：战技展开璇玑屏 -> 普攻积攒星璇 -> 爆发消耗屏风并获得 7 枚星璇 -> 重击发射全部星璇
    req = ActionRequest(party=[ning, zhongli], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_na = calculate_action(req.model_copy(update={"action": cast_normal_attack()}))
    req = apply_action_result(req, res_na)

    res_q = calculate_action(req.model_copy(update={"action": cast_burst()}))
    req = apply_action_result(req, res_q)

    res_ca = calculate_action(req.model_copy(update={"action": cast_charged_attack()}))
    print(
        f"显式接口：战技={res_e.damages[0].expected:.1f}，普攻(2枚)={sum(d.expected for d in res_na.damages):.1f}，"
        f"爆发(12枚)={sum(d.expected for d in res_q.damages):.1f}，"
        f"重击(1+7枚星璇)={sum(d.expected for d in res_ca.damages):.1f}"
    )

    # 2. 按帧战斗：战技 -> 冲刺穿过屏风(突破四+12%岩伤) -> 爆发(C2重置战技冷却+C6获得7枚星璇) -> 重击 -> 战技
    battle = simulate_battle(
        BattleRequest(
            party=[ning, zhongli],
            damage_mode="expected",
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="ningguang", action="skill"),
                        ActionCommand(actor="ningguang", action="dash"),
                        ActionCommand(actor="ningguang", action="burst"),
                        ActionCommand(actor="ningguang", action="charged_attack"),
                        ActionCommand(actor="ningguang", action="skill"),
                        Wait(frames=180),
                    ]
                )
            ],
        )
    )
    print(f"按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
