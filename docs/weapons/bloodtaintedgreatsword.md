# weapon:bloodtaintedgreatsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:bloodtaintedgreatsword.damage_bonus`<br>踏火息雷 | hit | 本次命中时敌人处于火元素或雷元素影响下（含燃烧、感电等并存附着），不限伤害类型与前后台 | 造成的伤害提高 12%/15%/18%/21%/24% | [hit_damage_bonus](../../src/gi_simulator/equipment/weapons/lions_roar/mechanics.py) |
