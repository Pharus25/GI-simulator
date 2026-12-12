"""菲米尼：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.freminet import (
    CHARACTER_ID,
    cast_burst,
    cast_skill,
)


def main():
    freminet = PartyMember(character=load_character("freminet", level=90, ascension=6), constellation=2)
    # 1. 单步显式：战技上挑进入佩伊刻计 + 普攻叠阶并追击霜寒 + 再次战技施放高压粉碎（二命回能）
    req_e = ActionRequest(party=[freminet], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req_e)
    req_n1 = apply_action_result(req_e, res_e).model_copy(
        update={"action": SkillAction(character_key="freminet", character_id=CHARACTER_ID, key="normal_attack_1")}
    )
    res_n1 = calculate_action(req_n1)
    req_p = apply_action_result(req_n1, res_n1).model_copy(update={"action": cast_skill()})
    res_p = calculate_action(req_p)
    print(
        f"上挑（期望）：{res_e.damages[0].expected:.1f}，"
        f"普攻后阶数：{res_n1.character_states[CHARACTER_ID].skill_stacks}，"
        f"一阶高压粉碎段数：{len(res_p.damages)}，"
        f"二命回能：{sum(e.amount for e in res_p.energy_events):.1f}"
    )

    # 2. 按帧战斗：心海 + 申鹤 + 万叶 + 菲米尼（冻结碎冰队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character("sangonomiyakokomi"), constellation=0),
            PartyMember(character=load_character("shenhe"), constellation=0),
            PartyMember(character=load_character("kaedeharakazuha"), constellation=0),
            PartyMember(character=load_character("freminet"), constellation=0),
        ],
        equipment_states={"shenhe": {"energy": 80}, "kaedeharakazuha": {"energy": 60}, "freminet": {"energy": 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action="skill"),
            Swap(actor="shenhe"),
            ActionCommand(action="skill"),
            ActionCommand(action="burst"),
            Swap(actor="kaedeharakazuha"),
            ActionCommand(action="burst"),
            ActionCommand(action="skill"),
            ActionCommand(action="high_plunge"),
            Swap(actor="freminet"),
            ActionCommand(action="skill"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="burst"),
            ActionCommand(action="skill"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="skill"),
            Wait(frames=120),
        ])],
        damage_mode="expected",
        log_mode="full",
        seed=1,
    ))
    print(f"按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
