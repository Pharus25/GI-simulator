"""赛索斯：显式动作与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.sethos import CHARACTER_ID, cast_aimed


def main():
    sethos = PartyMember(character=load_character("sethos", level=90, ascension=6), constellation=0)

    # 1. 显式动作：贯影箭（攻击力 + 元素精通 + 热砂炫影）
    result = calculate_action(ActionRequest(party=[sethos], caster_index=0, active_index=0, action=cast_aimed()))
    print(f"贯影箭期望伤害：{result.damages[0].expected:.1f}")

    # 2. 按帧战斗：激化队，贯影箭消耗能量缩短蓄力，战技触发反应恢复能量，爆发期间普攻转为瞑弦矢
    battle = simulate_battle(BattleRequest(
        party=[sethos, PartyMember(character=load_character("nahida", level=90, ascension=6))],
        equipment_states={"sethos": {"energy": 60}},
        rotations=[Rotation(steps=[
            Swap(actor="nahida"), ActionCommand(action="skill"), Swap(actor="sethos"),
            ActionCommand(action="burst"), *[ActionCommand(action="normal")] * 9,
            ActionCommand(action="skill"), Swap(actor="nahida"), Wait(frames=60), Swap(actor="sethos"),
            ActionCommand(action="charged_attack"), Wait(frames=60),
        ])],
        damage_mode="expected", log_mode="full", seed=1,
    ))
    bolts = sum(log.kind == "damage" and log.actor == CHARACTER_ID and "瞑弦矢" in log.details["skill"]
                for log in battle.logs)
    print(f"按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，瞑弦矢命中：{bolts} 次")


if __name__ == "__main__":
    main()
