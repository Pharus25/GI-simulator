# weapon:serenityscall 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:serenityscall.reaction`<br>沉声止语 | event / party_buffs | 装备者触发元素反应（含后台，跳过持续中燃烧） | 12 秒内生命值上限提升（可刷新）；队伍月兆等级 ≥ 2（满辉）时额外提高同样一份 | [on_reaction](../../src/gi_simulator/equipment/weapons/serenitys_call/mechanics.py) |
| `weapon:serenityscall.expiry`<br>效果结束 | expiry | 12 秒持续时间结束 | 生命值上限提升失效 | [expire_serenitys_call](../../src/gi_simulator/equipment/weapons/serenitys_call/mechanics.py) |
