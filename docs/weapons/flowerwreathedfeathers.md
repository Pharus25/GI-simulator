# weapon:flowerwreathedfeathers 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:flowerwreathedfeathers.aim_stack`<br>未至的花序 | on_cast / collect | 装备者在场开始瞄准射击（排除达达利亚近战形态重击），且 30 帧触发间隔未生效 | 进入 30 帧间隔、重置离开瞄准计时，并使重击伤害提升层数 +1（至多 6 层），每层使重击伤害提升 6%/7.5%/9%/10.5%/12%（命中时实时读取） | [on_cast_action](../../src/gi_simulator/equipment/weapons/flower_wreathed_feathers/mechanics.py) |
| `weapon:flowerwreathedfeathers.leave_aim`<br>未至的花序·离开瞄准 | on_cast / battle / expiry | 装备者从瞄准状态转为非瞄准动作、瞄准动画自然结束或切人离开，且 10 秒后仍未处于在场瞄准状态 | 移除已叠加的重击增伤层数 | [expire_in_place](../../src/gi_simulator/equipment/weapons/flower_wreathed_feathers/mechanics.py) |
