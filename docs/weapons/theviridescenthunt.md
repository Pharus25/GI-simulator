# weapon:theviridescenthunt 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:theviridescenthunt.cyclone`<br>苍翠之风 | battle | 装备者在前台，普通攻击或重击命中，不在冷却中，且 50% 概率判定成功（失败不进入冷却） | 从触发帧起第 1 帧开始每 30 帧造成 1 次、共 9 次 40%/50%/60%/70%/80% 攻击力的物理伤害（武器伤害，锁触发帧面板，切人不取消），并进入 14/13/12/11/10 秒冷却 | [resolved](../../src/gi_simulator/equipment/weapons/the_viridescent_hunt/battle.py) |
