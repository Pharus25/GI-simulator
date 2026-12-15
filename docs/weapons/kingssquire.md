# weapon:kingssquire 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:kingssquire.teachings`<br>迷宫之王的教导·森林教诲 | on_cast / collect | 装备者在前台施放元素战技或元素爆发，且不在 20 秒（1200 帧）冷却中 | 获得「森林教诲」12 秒（720 帧），元素精通提升 60/80/100/120/140 点，并进入 20 秒冷却；切换角色时提前移除 | [on_skill_or_burst_cast](../../src/gi_simulator/equipment/weapons/kings_squire/mechanics.py) |
| `weapon:kingssquire.proc`<br>迷宫之王的教导·退场或结束伤害 | on_transition / expiry | 「森林教诲」持续 12 秒到期（第 720 帧仍在生效）或装备者退场被提前移除，仅触发一次 | 先移除增益并锁定当前面板，1 帧后对附近一名敌人造成 100%/120%/140%/160%/180% 攻击力的物理伤害（无附着） | [remove_on_transition](../../src/gi_simulator/equipment/weapons/kings_squire/mechanics.py) |
