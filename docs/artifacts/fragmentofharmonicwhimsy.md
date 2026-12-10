# artifact:fragmentofharmonicwhimsy 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:fragmentofharmonicwhimsy.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力提高18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:fragmentofharmonicwhimsy.stacks`<br>生命之契变化叠层 | on_health_events | 至少装备4件，装备者的生命之契数值提升或降低 | 每层伤害 +18%，至多 3 层，共用 6 秒持续时间 | [on_health_events](../../src/gi_simulator/equipment/artifacts/harmonic_whimsy/mechanics.py) |
