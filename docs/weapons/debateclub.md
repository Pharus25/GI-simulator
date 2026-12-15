# weapon:debateclub 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:debateclub.activate`<br>有话直说 | on_cast | 装备者在场施放元素战技（动作开始时） | 清除 3 秒伤害冷却，获得持续 15 秒的效果 | [activate_on_skill](../../src/gi_simulator/equipment/weapons/debate_club/mechanics.py) |
| `weapon:debateclub.proc`<br>有话直说·伤害 | hit | 效果期间，装备者在场以普通攻击或重击命中敌人，且不在 3 秒冷却中 | 进入 3 秒冷却，触发当帧锁面板，1 帧后在小范围内造成 60%/75%/90%/105%/120% 攻击力的物理伤害 | [trigger_proc](../../src/gi_simulator/equipment/weapons/debate_club/mechanics.py) |
| `weapon:debateclub.expiry`<br>效果或冷却结束 | expiry | 15 秒效果或 3 秒冷却到期 | 移除效果或恢复可触发状态 | [expire_debate_club](../../src/gi_simulator/equipment/weapons/debate_club/mechanics.py) |
