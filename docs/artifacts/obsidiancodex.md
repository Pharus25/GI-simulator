# artifact:obsidiancodex 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:obsidiancodex.blessing`<br>2件套·夜魂加持增伤 | buffs | 至少装备2件，装备者处于夜魂加持且在场 | 造成的伤害提高 15% | [collect](../../src/gi_simulator/equipment/artifacts/obsidian_codex/mechanics.py) |
| `artifact:obsidiancodex.crit`<br>4件套·消耗夜魂值 | event | 至少装备4件，装备者在场时累计消耗 1 点夜魂值（1 秒一次） | 暴击率提高 40%，持续 6 秒 | [on_consume](../../src/gi_simulator/equipment/artifacts/obsidian_codex/mechanics.py) |
