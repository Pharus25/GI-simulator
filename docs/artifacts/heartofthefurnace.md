# artifact:heartofthefurnace 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:heartofthefurnace.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力 +18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:heartofthefurnace.forge`<br>星烁触发 | event / on_reaction_damage | 至少装备4件，装备者触发星超导、星扩散，或造成星烁反应伤害（含直接伤害；不要求在场） | 12 秒内装备者攻击力 +12%，全队星烁反应伤害 +50%（同名套装不叠加），再次触发刷新 | [grant_forge](../../src/gi_simulator/equipment/artifacts/heartofthefurnace/mechanics.py) |
