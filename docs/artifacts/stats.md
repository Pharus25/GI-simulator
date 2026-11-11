# artifact:stats 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:stats.main_substats`<br>圣遗物主副词条 | collect | 角色装备了有效圣遗物配置 | 汇总各部位主词条与副词条总量，形成独立属性修饰；元素伤害加成按元素保存 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
