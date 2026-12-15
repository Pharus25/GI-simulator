# weapon:skyridersword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skyridersword.atk`<br>决心 | on_cast / collect | 装备者在场施放元素爆发时触发（重复施放刷新；卡肉不延长；移动速度提升不模拟） | 15 秒内攻击力提高 12%/15%/18%/21%/24% | [on_burst_cast](../../src/gi_simulator/equipment/weapons/skyrider_sword/mechanics.py) |
| `weapon:skyridersword.expiry`<br>决心结束 | expiry | 15 秒持续时间结束 | 攻击力加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/skyrider_sword/mechanics.py) |
