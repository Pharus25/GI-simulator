# artifact:nightoftheskysunveiling 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:nightoftheskysunveiling.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素精通提高80点 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:nightoftheskysunveiling.intent`<br>月辉明光·蓄念 | event | 至少装备4件，装备者在场上时队伍触发月曜反应 | 装备者暴击率按月兆提升（初辉 15%、满辉 30%），持续 4 秒；期间全队月曜反应伤害提升 10%，不可叠加 | [grant_intent](../../src/gi_simulator/equipment/artifacts/night_of_the_skys_unveiling/mechanics.py) |
