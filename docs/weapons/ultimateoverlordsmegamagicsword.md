# weapon:ultimateoverlordsmegamagicsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ultimateoverlordsmegamagicsword.attack`<br>加油！ | collect | 常驻生效（按 gcsim 默认 6 位美露莘、额外加成拉满实现） | 攻击力提升 12%/15%/18%/21%/24%，并进一步提升 12%/15%/18%/21%/24%（合计 24%/30%/36%/42%/48%） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/ultimate_overlords_mega_magic_sword/mechanics.py) |
