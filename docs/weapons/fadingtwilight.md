# weapon:fadingtwilight 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:fadingtwilight.damage`<br>渊中霞彩 | collect | 常驻，按当前状态（夕暮 / 流霞 / 朝晖）提供全伤害加成；命中时实时读取当前状态 | 造成的伤害提升 6%/10%/14%（R1）至 12%/20%/28%（R5） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/fading_twilight/mechanics.py) |
| `weapon:fadingtwilight.cycle`<br>渊中霞彩·状态转换 | on_hit / on_reaction_damage | 装备者攻击命中敌人（含后台攻击与反应伤害）且不在 7 秒（420 帧）转换冷却中 | 按 夕暮 → 流霞 → 朝晖 → 夕暮 顺序转换到下一状态（本次命中仍使用转换前状态），并进入 7 秒冷却 | [advance_cycle](../../src/gi_simulator/equipment/weapons/fading_twilight/mechanics.py) |
