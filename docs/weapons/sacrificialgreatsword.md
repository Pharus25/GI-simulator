# weapon:sacrificialgreatsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sacrificialgreatsword.reset`<br>重置元素战技冷却 | hit | 装备者在场，元素战技造成伤害，战技处于冷却中且限频就绪；概率不足 100% 时须显式确认判定成功（按帧战斗用战斗随机数），武器设为必定触发（always_proc）时不判定概率 | 重置元素战技冷却并启动按精炼的限频；显式接口由调用方重置自己的冷却记录 | [reset_skill_cooldown](../../src/gi_simulator/equipment/weapons/sacrificial_sword/mechanics.py) |
