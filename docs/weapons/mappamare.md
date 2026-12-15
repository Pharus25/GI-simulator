# weapon:mappamare 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:mappamare.stacks`<br>注能之卷 | collect / event | 装备者在场时触发任意元素反应（含超绽放、烈绽放等，不含燃烧持续伤害） | 获得 1 层全元素伤害加成（火水冰雷风岩草，不含物理），至多 2 层，持续 10 秒并刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/mappa_mare/mechanics.py) |
| `weapon:mappamare.expiry`<br>增益到期 | expiry | 10 秒（600 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除全元素伤害加成与层数 | [expire_mappa_mare](../../src/gi_simulator/equipment/weapons/mappa_mare/mechanics.py) |
