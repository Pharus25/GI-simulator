# weapon:deathmatch 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:deathmatch.single_target`<br>角斗士 | collect_buffs | 身边的敌人少于 2 个时（本项目单目标模型常驻满足，第 0 帧起生效） | 攻击力提升 24%/30%/36%/42%/48% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/deathmatch/mechanics.py) |
| `weapon:deathmatch.multi_target`<br>角斗士 | collect_buffs | 身边至少有 2 个敌人时（本项目单目标模型未模拟此分支） | 攻击力与防御力各提升 16%/20%/24%/28%/32%（仅文档与参数校验保留，战斗中不触发） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/deathmatch/mechanics.py) |
