# weapon:seasonedhuntersbow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:seasonedhuntersbow.base_attack`<br>基础攻击力 | collect | 装备即生效 | 只提供基础攻击力；一、二星武器没有副属性和被动，最高 70 级（突破 4 阶），不能精炼 | [weapon_stats](../../src/gi_simulator/equipment/weapons/builds.py) |
