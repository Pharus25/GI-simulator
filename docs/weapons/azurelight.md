# weapon:azurelight 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:azurelight.skill_window`<br>战技攻击力窗口 | cast | 首次施放元素战技，且不是后续动作 | 刷新持续12秒的攻击力提升窗口；读取窗口内攻击力加成 | [activate_skill_window](../../src/gi_simulator/equipment/weapons/azurelight/mechanics.py) |
| `weapon:azurelight.zero_energy`<br>零能量增益 | collect | 武器窗口已激活且当前能量为零 | 追加攻击力与暴击伤害 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/azurelight/mechanics.py) |
