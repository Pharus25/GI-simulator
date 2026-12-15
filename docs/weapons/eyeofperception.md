# weapon:eyeofperception 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:eyeofperception.orb`<br>回响 | resolved | 装备者的普通攻击或重击命中敌人后（不要求在场，不含反应伤害），冷却就绪且 50% 概率判定成功（always_proc=True 时跳过概率；失败不进冷却） | 按触发时锁定的面板，10 帧后对敌人造成一次昭心法球物理伤害并进入精炼冷却；单目标模型下首目标已带 36 帧已弹射标记，不发生额外弹射 | [resolved](../../src/gi_simulator/equipment/weapons/eye_of_perception/battle.py) |
