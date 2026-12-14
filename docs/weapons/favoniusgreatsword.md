# weapon:favoniusgreatsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:favoniusgreatsword.critical_particles`<br>暴击产球 | hit | 装备者在场、命中且暴击、冷却就绪；概率不足100%时须显式判定成功，显式失败始终拒绝；武器设为必定触发（always_proc）时不要求暴击和概率判定 | 生成3个无元素微粒并启动精炼对应冷却 | [trigger_critical_particles](../../src/gi_simulator/equipment/weapons/favonius/mechanics.py) |
