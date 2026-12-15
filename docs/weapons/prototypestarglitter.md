# weapon:prototypestarglitter 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:prototypestarglitter.damage_bonus`<br>嗜魔 | cast | 装备者本人在场施放元素战技后 | 普通攻击和重击造成的伤害提高 8%/10%/12%/14%/16%，持续 12 秒，至多叠加 2 层；再次施放叠加并刷新全部层数的持续时间 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/prototype_starglitter/mechanics.py) |
| `weapon:prototypestarglitter.expiry`<br>状态到期 | expiry | 12 秒持续时间结束 | 全部层数清零 | [expire_prototype_starglitter](../../src/gi_simulator/equipment/weapons/prototype_starglitter/mechanics.py) |
