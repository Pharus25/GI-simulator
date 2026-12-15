# weapon:ringofyaxche 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ringofyaxche.crown`<br>玉锻之冕 | on_cast / collect | 装备者在前台施放元素战技（无冷却；再次施放刷新并重算） | 获得 10 秒普通攻击伤害提升，数值在施放时按当时生命值上限算定：min(上限, 生命值上限 / 1000 × 每千点增伤)（命中时实时读取） | [on_skill_cast](../../src/gi_simulator/equipment/weapons/ring_of_yaxche/mechanics.py) |
| `weapon:ringofyaxche.expiry`<br>玉锻之冕·结束 | expiry | 10 秒（600 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除普通攻击伤害加成 | [expire_ring_of_yaxche](../../src/gi_simulator/equipment/weapons/ring_of_yaxche/mechanics.py) |
