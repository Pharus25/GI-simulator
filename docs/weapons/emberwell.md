# weapon:emberwell 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:emberwell.attack`<br>燃于雪原的星火·攻击力 | event / collect | 装备者触发任意元素反应（含后台，跳过持续中燃烧） | 12 秒内攻击力提升（与星烁窗口各自独立刷新） | [on_reaction](../../src/gi_simulator/equipment/weapons/emberwell/mechanics.py) |
| `weapon:emberwell.stellar`<br>燃于雪原的星火·星烁增伤 | event / collect | 装备者触发星烁反应（星超导或星扩散，含后台；不认造成星烁反应伤害） | 12 秒内装备者造成的星烁反应伤害提升（与攻击力窗口各自独立刷新） | [on_reaction](../../src/gi_simulator/equipment/weapons/emberwell/mechanics.py) |
| `weapon:emberwell.expiry`<br>效果结束 | expiry | 攻击力或星烁增伤的 12 秒窗口结束 | 对应增益失效 | [expire_emberwell](../../src/gi_simulator/equipment/weapons/emberwell/mechanics.py) |
