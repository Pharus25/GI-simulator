# weapon:snowtombedstarsilver 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:snowtombedstarsilver.proc`<br>霜葬 | hit | 装备者在前台以普通攻击或重击命中敌人、不在 10 秒冷却中，且按精炼 60%～100% 概率判定成功（精炼 5 概率 100% 或武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却） | 触发时锁定面板与倍率（敌人处于冰附着或冻结下改用 200%～360%，否则 80%～140%），1 帧后造成对应攻击力倍率的物理伤害，并进入 10 秒冷却 | [trigger_proc](../../src/gi_simulator/equipment/weapons/snowtombed_starsilver/mechanics.py) |
