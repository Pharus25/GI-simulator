"""运行 python -m examples.skill_action，演示爆发、减抗和单次持续治疗。"""

from gi_simulator import (
    ActionRequest,
    Buff,
    Enemy,
    PartyMember,
    apply_effects,
    calculate_action,
    load_character,
)
from gi_simulator.skills.escoffier import actions as escoffier


def main() -> None:
    request = ActionRequest(
        action=escoffier.cast_burst(level=10),
        party=[
            PartyMember(
                character=load_character("escoffier", level=90, ascension=6),
                buffs=[Buff(name="固定攻击力加成", flat_attack=1000)],
            ),
            PartyMember(
                character=load_character("barbara"),
                buffs=[Buff(name="受治疗加成", incoming_healing_bonus=10)],
            ),
            PartyMember(character=load_character("kaeya")),
            PartyMember(character=load_character("xingqiu")),
        ],
        caster_index=0,  # 技能来源：爱可菲
        active_index=1,  # 当前场上角色：芭芭拉
        enemy=Enemy(level=90, resistance=10),
        enemy_buffs=[],
        hit=True,
    )

    # 一次爆发同时产生伤害、全队治疗、命中减抗与持续治疗说明。
    result = calculate_action(request)
    print("元素爆发伤害（本次新触发的减抗尚未计入）：")
    print(result.damages[0].to_display_json())
    print("全队即时治疗：")
    for item in result.healings:
        name = request.party[item.target_index].character.name
        print(f"  {name}：{item.healing.amount:.2f}")

    print("本次施加的减益：")
    for effect in result.applied_effects:
        print(f"  {effect.buff.name}，持续 {effect.duration:g} 秒")
        for element, amount in effect.buff.elemental_resistance_shred.items():
            print(f"    {element.value} 抗性降低 {amount:.0%}")

    # 显式应用到新请求；原 request 不变，重复应用同一效果只刷新。
    next_request = apply_effects(request, result.applied_effects)
    # 假定此时战技持续攻击已经存在，手动计算其中一次。
    next_request.action = escoffier.cast_skill_tick(level=10)
    next_result = calculate_action(next_request)
    print("减抗生效后的战技持续攻击：")
    print(next_result.damages[0].to_display_json())
    next_request = apply_effects(next_request, next_result.applied_effects)

    # 本例爆发在突破一解锁后会返回一个康复食疗周期效果。
    recovery = result.periodic_effects[0]
    print(f"持续治疗：间隔 {recovery.interval:g} 秒，持续 {recovery.duration:g} 秒")
    next_request.action = recovery.action  # 等价于 escoffier.recovery_tick()
    healing = calculate_action(next_request).healings[0]
    target = next_request.party[healing.target_index].character
    print(f"一次康复食疗：{target.name} 回复 {healing.healing.amount:.2f}")
    print("本例不推进时间；持续效果需在有效期内手动调用，到期减益需自行移除。")


if __name__ == "__main__":
    main()
