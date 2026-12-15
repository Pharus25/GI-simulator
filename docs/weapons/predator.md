# weapon:predator 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:predator.aloy_atk`<br>强力攻击·埃洛伊 | collect | 埃洛伊装备（同 gcsim 默认视为 PlayStation® 平台生效） | 攻击力固定提升 66 点 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/predator/mechanics.py) |
| `weapon:predator.stacks`<br>强力攻击 | on_hit / collect | 装备者在前台对敌人造成非零冰元素伤害 | 叠加一层（至多 2 层，共用 6 秒并在每次触发时刷新，到期清零），每层使普通攻击与重击伤害提升 10%（命中时实时读取） | [on_cryo_damage](../../src/gi_simulator/equipment/weapons/predator/mechanics.py) |
| `weapon:predator.expiry`<br>效果结束 | expiry | 6 秒内未再次叠加 | 清空层数 | [expire_in_place](../../src/gi_simulator/equipment/weapons/predator/mechanics.py) |
