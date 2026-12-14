# weapon:rainslasher 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:rainslasher.damage_bonus`<br>止水息雷 | hit | 本次命中时敌人处于水元素或雷元素影响下（含感电等水雷并存附着，不含冻结、激化），不限伤害类型与前后台 | 造成的伤害提高 20%/24%/28%/32%/36% | [hit_damage_bonus](../../src/gi_simulator/equipment/weapons/lions_roar/mechanics.py) |
