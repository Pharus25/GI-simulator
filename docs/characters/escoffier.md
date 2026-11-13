# character:escoffier 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:escoffier.c1_cast`<br>一命水冰协奏 | prepare_action | 一命、突破四、四人队伍全为水冰，施放战技或爆发 | 全队获得十五秒冰元素暴击伤害加成 | [c1_on_cast](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c2_grant`<br>二命冷冻甜品备餐 | prepare_action | 二命施放战技 | 获得五次十五秒冷冻甜品增伤机会 | [c2_on_skill](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c2_consume`<br>二命冷冻甜品增伤 | before_hit | 其他前台角色造成适用的冰元素命中且有剩余次数 | 消耗一次，追加爱可菲攻击力百分之二百四十的基础伤害 | [c2_additive_damage](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c4_grant`<br>四命复苏次数 | prepare_action | 四命且突破一，施放元素爆发 | 获得七次复苏强化机会 | [c4_on_burst](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c4_recovery`<br>四命复苏强化 | prepare_action | 复苏治疗且有剩余次数，使用已确认触发或期望模式 | 治疗翻倍并回能，或按暴击率计算期望值 | [c4_on_recovery](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c6_grant`<br>六命芭菲备餐 | prepare_action | 六命施放战技 | 刷新六次特级冻霜芭菲机会 | [c6_on_skill](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c6_followup`<br>六命特级冻霜芭菲 | prepare_action | 六命有剩余次数且调用方确认追击就绪 | 消耗一次芭菲机会 | [c6_on_followup](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.inspiration`<br>灵感浸渍的调味 | action | 突破四，战技或爆发适用命中，队伍有水冰角色 | 按水冰角色人数施加水冰抗性降低 | [apply_inspiration_shred](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.cold_storage`<br>低温烹饪冷冻柜 | action | 施放元素战技 | 安排冷冻柜持续冰元素攻击，间隔由调用方推进 | [build_effects](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.burst_recovery`<br>即席料理与复苏 | action | 施放元素爆发 | 治疗全队；突破一安排复苏前台治疗，四命延长持续时间 | [prepare_burst_recovery](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.recovery_heal`<br>复苏持续治疗 | action | 突破一且调用方执行复苏治疗周期 | 按爱可菲攻击力治疗当前前台角色 | [build_effects](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/escoffier/definition.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `character:escoffier.c1_cast` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 全队获得十五秒冰元素暴击伤害加成 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.c2_grant` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 获得五次十五秒冷冻甜品增伤机会 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.c2_consume` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 消耗一次，追加爱可菲攻击力百分之二百四十的基础伤害 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.c4_grant` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 获得七次复苏强化机会 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.c4_recovery` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 治疗翻倍并回能，或按暴击率计算期望值 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.c6_grant` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 刷新六次特级冻霜芭菲机会 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.c6_followup` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 消耗一次芭菲机会 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.inspiration` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 按水冰角色人数施加水冰抗性降低 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.cold_storage` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 安排冷冻柜持续冰元素攻击，间隔由调用方推进 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.burst_recovery` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 治疗全队；突破一安排复苏前台治疗，四命延长持续时间 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.recovery_heal` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 按爱可菲攻击力治疗当前前台角色 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
| `character:escoffier.talent_levels` | 施放 / 逐命中 / 复苏治疗抽样 / 前台普重下落命中 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | 冷冻柜21次；复苏9/15次；C2/C4/C6次数；增益按版本到期 | [test_battle.py](../../tests/test_battle.py): test_escoffier_c4_and_c6_counts, test_burst_energy_and_recovery_count, test_fractional_period_has_no_drift_and_expected_count |
