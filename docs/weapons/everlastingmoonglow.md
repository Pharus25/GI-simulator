# weapon:everlastingmoonglow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:everlastingmoonglow.healing_bonus`<br>白夜皓月·治疗加成 | buffs | 常驻 | 治疗加成按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/everlasting_moonglow/mechanics.py) |
| `weapon:everlastingmoonglow.normal_damage`<br>白夜皓月·普攻伤害 | hit | 装备者的普通攻击伤害 | 追加装备者生命值上限按精炼比例的基础伤害 | [normal_hit](../../src/gi_simulator/equipment/weapons/everlasting_moonglow/mechanics.py) |
| `weapon:everlastingmoonglow.window`<br>白夜皓月·施放爆发 | cast | 装备者施放元素爆发 | 十二秒内普通攻击命中可恢复元素能量 | [open_window](../../src/gi_simulator/equipment/weapons/everlasting_moonglow/mechanics.py) |
| `weapon:everlastingmoonglow.energy`<br>白夜皓月·恢复能量 | hit | 窗口内装备者的普通攻击命中敌人（每 0.1 秒至多一次） | 恢复零点六点元素能量 | [restore_energy](../../src/gi_simulator/equipment/weapons/everlasting_moonglow/mechanics.py) |
| `weapon:everlastingmoonglow.expiry`<br>窗口结束 | expiry | 十二秒窗口或零点一秒间隔结束 | 关闭窗口或恢复可回能 | [expire_moonglow](../../src/gi_simulator/equipment/weapons/everlasting_moonglow/mechanics.py) |
