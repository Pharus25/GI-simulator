# weapon:blackmarrowlantern 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:blackmarrowlantern.bloom`<br>结契的凭证·绽放 | collect | 装备者触发绽放反应（不含超绽放、烈绽放） | 绽放反应造成的伤害提升 48%/60%/72%/84%/96% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/blackmarrow_lantern/mechanics.py) |
| `weapon:blackmarrowlantern.lunar_bloom`<br>结契的凭证·月绽放 | collect | 装备者造成直接月绽放伤害（月兆·满辉时额外提升） | 月绽放伤害提升 12%～24%；月兆·满辉时额外提升 12%～24% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/blackmarrow_lantern/mechanics.py) |
