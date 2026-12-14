# weapon:serpentspine 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:serpentspine.stack`<br>破浪 | battle / collect | 装备者在场时每 4 秒检查一次（退场不清空、计时不因切人重置）；显式接口可调用 add_serpent_spine_stack | 叠加 1 层破浪（至多 5 层），每层提高造成的伤害；按本地文本每层同时提高受到的伤害（gcsim 未实现易伤） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/serpent_spine/mechanics.py) |
| `weapon:serpentspine.loss`<br>受击减层 | on_health_events | 装备者在场受到伤害并实际扣血，每 1 秒至多触发一次（按 gcsim 实测限频）；本次受击按减层前层数结算 | 减少 1 层破浪并启动 1 秒减层限频 | [observe_damage_taken](../../src/gi_simulator/equipment/weapons/serpent_spine/mechanics.py) |
| `weapon:serpentspine.expiry`<br>限频结束 | expiry | 1 秒受击减层限频结束 | 恢复受击减层可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/serpent_spine/mechanics.py) |
