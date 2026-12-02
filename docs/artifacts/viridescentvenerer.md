# artifact:viridescentvenerer 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:viridescentvenerer.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 风元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:viridescentvenerer.swirl_bonus`<br>4件套扩散伤害 | collect | 至少装备4件，装备者参与的扩散或星扩散伤害 | 扩散反应伤害提升60%，星扩散提升20% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/viridescent/mechanics.py) |
| `artifact:viridescentvenerer.shred`<br>4件套抗性降低 | event / on_reaction_damage | 至少装备4件，在场的装备者触发扩散（对应元素）或星扩散（冰），或装备者的扩散伤害命中敌人（如琴的领域扩散角色自身元素，gcsim 同） | 敌人对应元素抗性降低40%，持续10秒；同元素效果不叠加 | [shred_on_swirl](../../src/gi_simulator/equipment/artifacts/viridescent/mechanics.py) |
