# weapon:wavebreakersfin 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:wavebreakersfin.burst_damage`<br>驭浪的海祇民 | party_buffs | 常驻，按队伍所有角色元素能量上限总和计算（仅对元素爆发伤害生效；无元素能量角色按 0 计） | 每 1 点能量上限使元素爆发伤害提高 0.12%/0.15%/0.18%/0.21%/0.24%，至多提高 40%/50%/60%/70%/80% | [party_burst_buffs](../../src/gi_simulator/equipment/weapons/wavebreaker/mechanics.py) |
