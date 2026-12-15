# weapon:clashofkings 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:clashofkings.buff`<br>棋中法度 | cast / collect_buffs | 装备者在场施放元素战技（每 12 秒至多触发一次） | 获得 6 秒「棋中法度」（攻击力与元素精通提升）及 12 秒「可延长」标记 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/clash_of_kings/mechanics.py) |
| `weapon:clashofkings.extend`<br>棋中法度·延长 | hit | 「棋中法度」与「可延长」标记生效期间，装备者在场重击命中敌人 | 移除「可延长」标记，使「棋中法度」剩余持续时间延长 6 秒（至多一次） | [on_charged_hit](../../src/gi_simulator/equipment/weapons/clash_of_kings/mechanics.py) |
| `weapon:clashofkings.expiry`<br>效果结束 | expiry | 「棋中法度」、12 秒冷却或 12 秒「可延长」标记结束 | 移除「棋中法度」或「可延长」标记，或结束触发冷却 | [expire_clash_of_kings](../../src/gi_simulator/equipment/weapons/clash_of_kings/mechanics.py) |
