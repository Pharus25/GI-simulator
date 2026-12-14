# weapon:prizedisshinblade-02 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:prizedisshinblade-02.penalty`<br>徊徊切舍刀·伤害降低 | collect | 常驻生效（不限伤害类型，附加伤害本身也受影响） | 装备者造成的伤害降低 50% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/prized_isshin_blade/mechanics.py) |
| `weapon:prizedisshinblade-02.proc`<br>徊徊切舍刀·祟灵 | on_hit / battle | 装备者在前台以普通攻击、重击或下落攻击命中敌人且不在 8 秒限频内 | 1 帧后造成 180% 攻击力的物理范围伤害，同时恢复等同于攻击力 100% 的生命值，进入 8 秒限频 | [trigger_cursed_spirit](../../src/gi_simulator/equipment/weapons/prized_isshin_blade/mechanics.py) |
| `weapon:prizedisshinblade-02.expiry`<br>限频结束 | expiry | 8 秒限频结束 | 恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/prized_isshin_blade/mechanics.py) |
