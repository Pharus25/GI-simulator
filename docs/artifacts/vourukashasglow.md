# artifact:vourukashasglow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:vourukashasglow.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 生命值提升20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:vourukashasglow.bonus`<br>战技与爆发增伤 | collect | 至少装备4件 | 元素战技与元素爆发伤害提升 10%，每层受伤层数再提高 80% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/vourukashas_glow/mechanics.py) |
| `artifact:vourukashasglow.stacks`<br>受伤叠层 | on_health_events | 装备者受到伤害（扣血原因 damage） | 获得一层，持续 5 秒，至多 5 层、各自计时 | [on_health_events](../../src/gi_simulator/equipment/artifacts/vourukashas_glow/mechanics.py) |
