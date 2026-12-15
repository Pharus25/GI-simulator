# weapon:waveridingwhirl 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:waveridingwhirl.whirl`<br>长牙飞去来 | on_cast / collect | 装备者在前台施放元素战技（每 15 秒至多触发一次） | 10 秒内生命值上限提升 values[0] + min(values[2], 队内水元素角色数 × values[1])（普通属性增益，非 Extra；游泳体力不模拟） | [on_skill_cast](../../src/gi_simulator/equipment/weapons/waveriding_whirl/mechanics.py) |
| `weapon:waveridingwhirl.expiry`<br>效果结束 | expiry | 10 秒持续时间结束或 15 秒冷却结束（到期帧仍生效，下一帧失效） | 清除生命值上限加成或恢复触发冷却 | [expire_waveriding_whirl](../../src/gi_simulator/equipment/weapons/waveriding_whirl/mechanics.py) |
