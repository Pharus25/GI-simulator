# artifact:blizzardstrayer 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:blizzardstrayer.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 冰元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:blizzardstrayer.cryo_crit`<br>4件套冰元素影响暴击 | hit | 至少装备4件，本次命中时敌人处于冰元素影响下（含冻结） | 暴击率提高20%；敌人冻结时再提高20% | [hit_crit_bonus](../../src/gi_simulator/equipment/artifacts/blizzard_strayer/mechanics.py) |
