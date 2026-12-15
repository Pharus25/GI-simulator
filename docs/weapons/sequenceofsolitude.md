# weapon:sequenceofsolitude 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sequenceofsolitude.proc`<br>静发 | on_hit / on_reaction_damage / battle | 装备者在场，其攻击命中敌人（含装备者触发的反应伤害，不含超绽放、烈绽放），且 15 秒冷却未生效 | 进入 15 秒冷却，并于 1 帧后在目标位置造成基于触发时生命值上限 40%/50%/60%/70%/80% 的物理范围伤害（武器伤害，无元素附着） | [trigger_proc](../../src/gi_simulator/equipment/weapons/sequence_of_solitude/mechanics.py) |
| `weapon:sequenceofsolitude.expiry`<br>静发冷却结束 | expiry | 15 秒冷却时间结束 | 恢复「静发」的触发资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/sequence_of_solitude/mechanics.py) |
