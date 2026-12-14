# weapon:sturdybone 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sturdybone.sprint_activate`<br>陷阵者的自矜 | on_cast | 装备者在场施放冲刺或替代冲刺 | 获得 18 次、持续 7 秒的普通攻击基础伤害附加窗口；再次冲刺重置次数与时间（冲刺体力消耗降低 15% 因引擎不模拟体力而未实现） | [on_sprint_cast](../../src/gi_simulator/equipment/weapons/sturdy_bone/mechanics.py) |
| `weapon:sturdybone.normal_additive`<br>陷阵者的自矜 | party_hit | 装备者在场且窗口剩余次数大于 0 时，自身普通攻击命中 | 按命中时实时总攻击力的对应比例附加普通攻击基础伤害，并消耗 1 次次数 | [sturdy_bone_hit](../../src/gi_simulator/equipment/weapons/sturdy_bone/mechanics.py) |
