# weapon:messenger 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:messenger.proc`<br>飞矢传书 | hit | 装备者在场，重击（非反应伤害）命中且命中要害（action.params.weakspot == 1 或显式输入 weak_point_hit=True），且不在 10 秒冷却中（按本地描述限重击；gcsim 未检查 AttackTagExtra） | 进入 10 秒冷却（600 帧，不模拟卡肉延长），1 帧后对敌人造成 100%/125%/150%/175%/200% 攻击力的物理伤害（触发帧锁面板），且必定暴击 | [trigger_messenger_proc](../../src/gi_simulator/equipment/weapons/messenger/mechanics.py) |
| `weapon:messenger.crit`<br>飞矢传书·必定暴击 | hit_buffs | 信使被动触发的物理伤害命中时 | 暴击率提高 100%（引擎将总暴击率上限封顶在 100%，保证期望与随机模式均必定暴击） | [hit_proc_crit_buff](../../src/gi_simulator/equipment/weapons/messenger/mechanics.py) |
