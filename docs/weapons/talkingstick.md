# weapon:talkingstick 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:talkingstick.attack`<br>「伶牙俐齿」·火元素 | on_event / expiry | 装备者承受火元素附着（SelfAuraEvent，按帧战斗只有场上角色会被附着），12 秒至多触发一次 | 攻击力提升 16%/20%/24%/28%/32%，持续 15 秒（限频内再次附着不刷新） | [on_self_aura](../../src/gi_simulator/equipment/weapons/talking_stick/mechanics.py) |
| `weapon:talkingstick.elemental`<br>「伶牙俐齿」·水冰雷草元素 | on_event / expiry | 装备者承受水、冰、雷或草元素附着（四种元素共用一个限频），12 秒至多触发一次 | 所有元素伤害加成提升 12%/15%/18%/21%/24%，持续 15 秒（限频内再次附着不刷新） | [on_self_aura](../../src/gi_simulator/equipment/weapons/talking_stick/mechanics.py) |
| `weapon:talkingstick.expiry`<br>增益或限频结束 | expiry | 15 秒持续时间或 12 秒限频结束 | 结束对应增益，或恢复对应效果的触发资格 | [expire_talking_stick](../../src/gi_simulator/equipment/weapons/talking_stick/mechanics.py) |
