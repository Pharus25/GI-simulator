# weapon:thunderingpulse 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thunderingpulse.attack`<br>攻击力提升 | collect | 装备即生效 | 攻击力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/thundering_pulse/mechanics.py) |
| `weapon:thunderingpulse.emblem`<br>飞雷之巴印 | collect | 普通攻击造成伤害后 5 秒（不含重击；物理伤害同样计入，伤害为 0 不计，gcsim）、在场施放元素战技后 10 秒、元素能量未满（需提供当前能量；无元素能量的角色常驻此层）各计一层 | 按层数提高普通攻击造成的伤害 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/thundering_pulse/mechanics.py) |
| `weapon:thunderingpulse.expiry`<br>巴印结束 | expiry | 普攻或战技巴印的持续时间结束 | 清除对应巴印 | [expire_thundering_pulse](../../src/gi_simulator/equipment/weapons/thundering_pulse/mechanics.py) |
