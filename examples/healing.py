"""运行 python -m examples.healing，计算爱可菲对芭芭拉的一次爆发治疗。"""

from gi_simulator import (
    Buff,
    Healing,
    HealingRequest,
    calculate_healing,
    load_character,
    load_skill_parameters,
)


def main() -> None:
    caster = load_character("escoffier", level=90, ascension=6)
    target = load_character("barbara", level=90, ascension=6)
    parameters = load_skill_parameters("escoffier", level=10)

    request = HealingRequest(
        caster=caster,
        target=target,
        healing=Healing(
            name="花刀技法",
            # 上游倍率为小数比例；Healing 的倍率以百分数输入。
            multiplier=parameters["burst_heal_percent"] * 100,
            flat=parameters["burst_heal_flat"],
        ),
        caster_buffs=[
            Buff(name="固定攻击力加成", flat_attack=1000),
            Buff(name="治疗加成", healing_bonus=20),
        ],
        target_buffs=[Buff(name="受治疗加成", incoming_healing_bonus=10)],
    )
    result = calculate_healing(request)

    print(f"治疗来源：{caster.name}，目标：{target.name}")
    print(f"计算使用的攻击力：{result.scaling_stat_value:.2f}")
    print(f"治疗倍率：{result.multiplier:.4%}，固定治疗量：{result.flat:.3f}")
    print(f"治疗加成：{result.healing_bonus:.2%}")
    print(f"受治疗加成：{result.incoming_healing_bonus:.2%}")
    print(f"理论治疗量：{result.amount:.2f}（未扣除溢出治疗）")


if __name__ == "__main__":
    main()
