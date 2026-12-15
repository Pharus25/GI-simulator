# weapon:darkironsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:darkironsword.atk`<br>过载 | on_event / collect | 装备者在场时触发超载、超导、星超导、感电、月感电、原激化、超激化、超绽放或雷元素扩散反应（后台不触发；卡肉不延长） | 12 秒内攻击力提高 20%/25%/30%/35%/40%，再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/dark_iron_sword/mechanics.py) |
| `weapon:darkironsword.expiry`<br>过载结束 | expiry | 12 秒持续时间结束 | 攻击力加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/dark_iron_sword/mechanics.py) |
