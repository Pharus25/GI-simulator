"""卡维：显式动作与按帧战斗最小示例。"""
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
from gi_simulator.skills.kaveh import CHARACTER_ID, cast_burst


def main():
    kaveh = PartyMember(character=load_character("kaveh", level=90, ascension=6), constellation=6)

    # 1. 显式动作：爆发后普攻转为草元素伤害并叠加元素精通
    burst = ActionRequest(party=[kaveh], caster_index=0, active_index=0, action=cast_burst())
    result = calculate_action(burst)
    normal = apply_action_result(burst, result).model_copy(update={
        "action": SkillAction(character_key="kaveh", character_id=CHARACTER_ID, key="normal_attack_1")})
    hit = calculate_action(normal)
    print(f"爆发期望伤害：{result.damages[0].expected:.1f}；一段普攻（草）期望伤害：{hit.damages[0].expected:.1f}；"
          f"突破四层数：{hit.character_states[CHARACTER_ID].mastery_stacks}")

    # 2. 按帧战斗：绽放队，战技、爆发与天园之光令草原核立即迸发
    battle = simulate_battle(BattleRequest(
        party=[kaveh, PartyMember(character=load_character("nahida", level=90, ascension=6)),
               PartyMember(character=load_character("xingqiu", level=90, ascension=6), constellation=6)],
        equipment_states={"kaveh": {"energy": 80}, "xingqiu": {"energy": 80}},
        rotations=[Rotation(steps=[
            Swap(actor="nahida"), ActionCommand(action="skill"),
            Swap(actor="xingqiu"), ActionCommand(action="skill"), ActionCommand(action="burst"),
            Swap(actor="kaveh"), ActionCommand(action="burst"), *[ActionCommand(action="normal")] * 4,
            ActionCommand(action="skill"), *[ActionCommand(action="normal")] * 4, Wait(frames=60),
        ])],
        damage_mode="expected", log_mode="full", seed=1,
    ))
    ruptured = sum(log.details.get("operation") == "rupture" for log in battle.logs)
    print(f"按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，提前迸发的草原核：{ruptured} 枚")


if __name__ == "__main__":
    main()
