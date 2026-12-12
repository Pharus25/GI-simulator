"""坎蒂丝：显式动作与按帧战斗最小示例。"""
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
from gi_simulator.skills.candace import cast_burst


def main():
    candace = PartyMember(character=load_character("candace", level=90, ascension=6), constellation=6)
    xiangling = PartyMember(character=load_character("xiangling", level=90, ascension=6), constellation=0)

    # 1. 显式动作：爆发赋予赤冕祝祷后，场上的长柄武器角色普攻附水并增伤
    burst = ActionRequest(party=[candace, xiangling], caster_index=0, active_index=0, action=cast_burst())
    result = calculate_action(burst)
    normal = apply_action_result(burst, result).model_copy(update={
        "caster_index": 1, "active_index": 1,
        "action": SkillAction(character_key="xiangling", character_id=xiangling.character.id, key="normal_attack_1")})
    hit = calculate_action(normal).damages[0]
    print(f"爆发期望伤害：{result.damages[0].expected:.1f}；香菱一段普攻（水附魔）期望伤害：{hit.expected:.1f}")

    # 2. 按帧战斗：换人触发水波冲击，六命由队友普攻触发衍潮冲击
    battle = simulate_battle(BattleRequest(
        party=[candace, xiangling],
        equipment_states={"candace": {"energy": 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action="skill"),
            ActionCommand(action="burst"),
            Swap(actor="xiangling"),
            *[ActionCommand(action="normal")] * 5,
            Swap(actor="candace"),
            Wait(frames=180),
            ActionCommand(action="skill_hold[perfect=1]"),
            Wait(frames=60),
        ])],
        damage_mode="expected", log_mode="attacks", seed=1,
    ))
    print(f"按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}")


if __name__ == "__main__":
    main()
