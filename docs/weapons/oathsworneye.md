# weapon:oathsworneye 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:oathsworneye.er`<br>微光的海渊民 | on_cast / collect | 装备者在前台施放元素战技时（动作开始时） | 10 秒内元素充能效率提升 24%/30%/36%/42%/48%，再次触发刷新持续时间 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/oathsworn_eye/mechanics.py) |
| `weapon:oathsworneye.expiry`<br>增益到期 | expiry | 10 秒（600 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除元素充能效率加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/oathsworn_eye/mechanics.py) |
