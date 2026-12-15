# weapon:luxurioussealord 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:luxurioussealord.burst_damage`<br>海洋的胜利 | collect | 常驻（仅对元素爆发伤害生效） | 元素爆发造成的伤害提升 12%/15%/18%/21%/24% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/luxurious_sea_lord/mechanics.py) |
| `weapon:luxurioussealord.proc`<br>海洋的胜利 | hit | 装备者在前台以元素爆发命中敌人，且不在 15 秒限频冷却中（本地描述未写前台限制，按 gcsim 实现） | 触发时锁定面板，1 帧后造成 100%/125%/150%/175%/200% 攻击力的物理范围伤害（武器技标签），并进入 15 秒冷却 | [trigger_proc](../../src/gi_simulator/equipment/weapons/luxurious_sea_lord/mechanics.py) |
| `weapon:luxurioussealord.expiry`<br>限频结束 | expiry | 15 秒限频结束 | 恢复召唤大鲔冲击的资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/luxurious_sea_lord/mechanics.py) |
