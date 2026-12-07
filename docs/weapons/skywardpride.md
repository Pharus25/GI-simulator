# weapon:skywardpride 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skywardpride.damage`<br>斩裂晴空的龙脊·伤害提高 | buffs | 常驻 | 造成的伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/skyward_pride/mechanics.py) |
| `weapon:skywardpride.window`<br>斩裂晴空的龙脊·施放爆发 | cast | 装备者在场时施放元素爆发 | 开启持续 20 秒、至多 8 次真空刃的窗口（重置次数） | [open_window](../../src/gi_simulator/equipment/weapons/skyward_pride/mechanics.py) |
| `weapon:skywardpride.vacuum_blade`<br>真空刃 | battle | 按帧战斗中，窗口持续期间装备者的普通攻击或重击命中（至多 8 次） | 一帧后额外造成攻击力按精炼比例的物理伤害（gcsim 同，无冷却） | [resolved](../../src/gi_simulator/equipment/weapons/skyward_pride/battle.py) |
| `weapon:skywardpride.expiry`<br>真空刃窗口结束 | expiry | 20 秒结束 | 关闭真空刃触发窗口并清零剩余次数 | [expire_skyward_pride](../../src/gi_simulator/equipment/weapons/skyward_pride/mechanics.py) |
