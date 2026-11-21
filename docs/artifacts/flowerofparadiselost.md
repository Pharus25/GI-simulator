# artifact:flowerofparadiselost 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:flowerofparadiselost.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素精通提高80点 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:flowerofparadiselost.bonus`<br>绽放类增伤 | collect | 至少装备4件，装备者参与的绽放 / 超绽放 / 烈绽放 / 月绽放伤害 | 伤害提升 40% / 10%，每层再提升该加成的 25% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/flower_of_paradise_lost/mechanics.py) |
| `artifact:flowerofparadiselost.stacks`<br>叠层 | event | 装备者触发绽放、超绽放、烈绽放或月绽放，1 秒一次 | 叠加一层（至多 4 层，共用 10 秒持续时间） | [gain_stack](../../src/gi_simulator/equipment/artifacts/flower_of_paradise_lost/mechanics.py) |
