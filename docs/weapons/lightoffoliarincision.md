# weapon:lightoffoliarincision 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:lightoffoliarincision.crit_rate`<br>暴击率 | buffs | 常驻 | 暴击率按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/foliar_incision/mechanics.py) |
| `weapon:lightoffoliarincision.gain`<br>裁叶·获得 | hit | 装备者在场，普通攻击造成元素伤害（每 12 秒一次；该次伤害不享受加成，gcsim 同） | 获得「裁叶」，持续 12 秒或生效 28 次 | [foliar_hit](../../src/gi_simulator/equipment/weapons/foliar_incision/mechanics.py) |
| `weapon:lightoffoliarincision.damage`<br>裁叶 | hit | 持有「裁叶」时装备者在场的普通攻击与元素战技伤害（每次消耗一次） | 伤害提高，提高值为元素精通按精炼的比例（命中时的元素精通） | [foliar_hit](../../src/gi_simulator/equipment/weapons/foliar_incision/mechanics.py) |
| `weapon:lightoffoliarincision.expiry`<br>裁叶·结束 | expiry | 「裁叶」持续时间或获得间隔结束 | 移除「裁叶」或允许再次获得 | [expire_foliar](../../src/gi_simulator/equipment/weapons/foliar_incision/mechanics.py) |
