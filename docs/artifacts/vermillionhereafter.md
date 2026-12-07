# artifact:vermillionhereafter 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:vermillionhereafter.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力 +18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:vermillionhereafter.window`<br>潜光 | cast | 至少装备4件，装备者在场施放元素爆发 | 开启（或重新开启）16 秒潜光，层数清零 | [open_window](../../src/gi_simulator/equipment/artifacts/vermillionhereafter/mechanics.py) |
| `artifact:vermillionhereafter.stacks`<br>生命值降低叠层 | health | 潜光期间装备者生命值降低，0.8 秒一次（gcsim 不区分是谁的生命值降低） | 攻击力再 +10%，至多 4 次 | [gain_stack](../../src/gi_simulator/equipment/artifacts/vermillionhereafter/mechanics.py) |
| `artifact:vermillionhereafter.bonus`<br>潜光攻击力 | collect | 潜光期间 | 攻击力 +8% + 10%×层数 | [collect_buffs](../../src/gi_simulator/equipment/artifacts/vermillionhereafter/mechanics.py) |
| `artifact:vermillionhereafter.switch`<br>退场移除 | switch | 装备者退场 | 潜光与层数立即消失 | [leave_field](../../src/gi_simulator/equipment/artifacts/vermillionhereafter/mechanics.py) |
