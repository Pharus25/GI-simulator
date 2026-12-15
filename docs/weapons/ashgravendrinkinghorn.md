# weapon:ashgravendrinkinghorn 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ashgravendrinkinghorn.proc`<br>图帕克之握 | on_hit / reaction / battle | 装备者在前台攻击命中敌人（不限伤害类型，含对敌人造成伤害的反应；每 15 秒至多触发一次） | 触发当帧锁面板，1 帧后对目标造成基于装备者生命值上限 40%/50%/60%/70%/80% 的物理范围伤害（无元素附着） | [trigger_proc](../../src/gi_simulator/equipment/weapons/ash_graven_drinking_horn/mechanics.py) |
| `weapon:ashgravendrinkinghorn.expiry`<br>冷却结束 | expiry | 15 秒（900 帧）冷却结束（到期帧仍处于冷却，下一帧就绪） | 恢复触发冷却 | [expire_ash_graven_drinking_horn](../../src/gi_simulator/equipment/weapons/ash_graven_drinking_horn/mechanics.py) |
