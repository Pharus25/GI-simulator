# weapon:wineandsong 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:wineandsong.attack`<br>变化万端·攻击力提升 | on_cast / collect | 装备者在前台使用冲刺或替代冲刺（不含普攻命中降低冲刺体力消耗，引擎不模拟体力） | 5 秒内攻击力提升 20%/25%/30%/35%/40%，再次触发刷新持续时间 | [on_sprint_cast](../../src/gi_simulator/equipment/weapons/wine_and_song/mechanics.py) |
| `weapon:wineandsong.expiry`<br>增益到期 | expiry | 5 秒（300 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除攻击力加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/wine_and_song/mechanics.py) |
