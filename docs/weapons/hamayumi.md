# weapon:hamayumi 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:hamayumi.damage_bonus`<br>浅濑之弭 | collect | 常驻生效；装备者当前元素能量等于元素能量上限时效果翻倍（命中时实时读取） | 普通攻击伤害提升 16%/20%/24%/28%/32%（满能量 32%/40%/48%/56%/64%），重击伤害提升 12%/15%/18%/21%/24%（满能量 24%/30%/36%/42%/48%） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/hamayumi/mechanics.py) |
