# weapon:lostprayertothesacredwinds 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:lostprayertothesacredwinds.stacks`<br>无边际的眷顾·元素伤害加成 | buffs | 装备者在场每 4 秒叠加 1 层，至多 4 层（移动速度提高 10% 不参与伤害计算） | 每层使装备者获得按精炼提升的全元素伤害加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/lost_prayer_to_the_sacred_winds/mechanics.py) |
| `weapon:lostprayertothesacredwinds.switch`<br>无边际的眷顾·离场清空 | switch | 装备者退场 | 清除已叠加的元素伤害加成层数 | [clear_on_leave](../../src/gi_simulator/equipment/weapons/lost_prayer_to_the_sacred_winds/mechanics.py) |
| `weapon:lostprayertothesacredwinds.battle`<br>无边际的眷顾·定时叠层 | battle | 战斗开始起每 4 秒检查一次，若装备者处于场上且未满 4 层 | 叠加 1 层元素伤害加成 | [initialize](../../src/gi_simulator/equipment/weapons/lost_prayer_to_the_sacred_winds/battle.py) |
