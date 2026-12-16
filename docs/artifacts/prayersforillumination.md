# artifact:prayersforillumination 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:prayersforillumination.self_aura_duration`<br>1件套缩短自身元素附着 | battle | 装备1件，装备者在场时自身被附着火元素 | 新附着的火元素持续时间乘以0.6；已有附着被补充时沿用原衰减速度（与自身附着的补充规则一致）。gcsim 未实现该套装 | [self_aura_duration](../../src/gi_simulator/equipment/artifacts/prayers/battle.py) |
