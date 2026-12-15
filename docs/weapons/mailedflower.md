# weapon:mailedflower 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:mailedflower.buff`<br>风与花的密语 | hit / on_event / collect | 装备者在前台以元素战技命中敌人，或装备者在前台触发任意元素反应（含碎冰，不含持续燃烧跳伤；本地描述未写前台限制，按 gcsim 实现） | 攻击力提升 12%/15%/18%/21%/24%、元素精通提升 48/60/72/84/96 点，持续 8 秒，重复触发刷新持续时间 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/mailed_flower/mechanics.py) |
| `weapon:mailedflower.expiry`<br>增益到期 | expiry | 8 秒持续时间结束 | 攻击力与元素精通加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/mailed_flower/mechanics.py) |
