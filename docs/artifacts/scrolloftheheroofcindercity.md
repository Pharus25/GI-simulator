# artifact:scrolloftheheroofcindercity 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:scrolloftheheroofcindercity.nightsoul_energy`<br>夜魂迸发回能 | event | 至少装备2件且收到显式夜魂迸发事件 | 为装备者恢复6点能量 | [restore_nightsoul_energy](../../src/gi_simulator/equipment/artifacts/scroll/mechanics.py) |
| `artifact:scrolloftheheroofcindercity.reaction_bonus`<br>反应元素增伤 | event | 装备者触发反应、至少装备4件、反应包含自身元素 | 全队获得反应元素12%增伤15秒；夜魂加持额外28%增伤20秒，两档独立到期 | [grant_reaction_bonuses](../../src/gi_simulator/equipment/artifacts/scroll/mechanics.py) |
