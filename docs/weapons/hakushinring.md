# weapon:hakushinring 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:hakushinring.reaction_bonus`<br>樱之斋宫 | event | 装备者在场时，自身触发雷元素相关反应（原激化、超激化、超导、星超导、超载、感电、月感电、雷扩散、雷结晶、超绽放；不含蔓激化/绽放/烈绽放及燃烧持续） | 队伍中元素类型为雷或该反应另一元素的角色，若该元素不在 1 秒内置冷却中，获得 10%～20% 对应元素伤害加成，持续 6 秒（同元素不叠加）；随后为本次加成过的元素进入 1 秒内置冷却 | [on_reaction](../../src/gi_simulator/equipment/weapons/hakushin_ring/mechanics.py) |
