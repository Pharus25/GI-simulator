# weapon:swordofdescension 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:swordofdescension.traveler_attack`<br>降世·旅行者 | buffs | 旅行者（空、荧）装备（同 gcsim 默认视为 PlayStation® 平台生效） | 攻击力固定提升 66 点 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/sword_of_descension/mechanics.py) |
| `weapon:swordofdescension.proc`<br>降世 | hit | 装备者在前台以普通攻击或重击命中敌人、不在 10 秒冷却中，且 50% 概率判定成功（武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却） | 1 帧后在小范围内造成 200% 攻击力的物理伤害，并进入 10 秒冷却 | [trigger_descension_proc](../../src/gi_simulator/equipment/weapons/sword_of_descension/mechanics.py) |
