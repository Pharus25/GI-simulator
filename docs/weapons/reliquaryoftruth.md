# weapon:reliquaryoftruth 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:reliquaryoftruth.crit_rate`<br>伪言的真意·暴击率 | collect | 装备即生效 | 按精炼提升装备者暴击率 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/reliquary_of_truth/mechanics.py) |
| `weapon:reliquaryoftruth.secret`<br>伪言之秘 | collect | 装备者自身在场施放元素战技后 12 秒内（与真识之月共存时提升至 1.5 倍） | 按精炼提升装备者元素精通 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/reliquary_of_truth/mechanics.py) |
| `weapon:reliquaryoftruth.moon`<br>真识之月 | collect | 装备者造成直接月绽放反应伤害后 4 秒内（与伪言之秘共存时提升至 1.5 倍） | 按精炼提升装备者暴击伤害 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/reliquary_of_truth/mechanics.py) |
| `weapon:reliquaryoftruth.triggers`<br>伪言的真意·触发 | on_cast / on_reaction_damage | 装备者在场施放战技触发伪言之秘；装备者造成直接月绽放伤害触发真识之月 | 开启或刷新对应状态持续时间 | [ReliquaryOfTruth](../../src/gi_simulator/equipment/weapons/reliquary_of_truth/mechanics.py) |
| `weapon:reliquaryoftruth.expiry`<br>伪言的真意·到期 | expiry | 伪言之秘 12 秒或真识之月 4 秒结束 | 移除对应状态 | [expire_reliquary_of_truth](../../src/gi_simulator/equipment/weapons/reliquary_of_truth/mechanics.py) |
