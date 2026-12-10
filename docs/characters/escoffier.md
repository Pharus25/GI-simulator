# character:escoffier 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:escoffier.c1_cast`<br>一命水冰协奏 | prepare_action | 一命、突破四、四人队伍全为水冰，施放战技或爆发 | 全队获得十五秒冰元素暴击伤害加成 | [c1_on_cast](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c2_grant`<br>二命冷煮备餐 | prepare_action | 二命施放战技 | 获得五次十五秒冷煮增伤机会 | [c2_on_skill](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c2_consume`<br>二命冷煮增伤 | before_hit | 其他前台角色造成适用的冰元素命中且有剩余次数 | 消耗一次，追加爱可菲攻击力百分之二百四十的基础伤害 | [c2_additive_damage](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c4_grant`<br>四命康复食疗次数 | prepare_action | 四命且突破一，施放元素爆发 | 获得七次康复食疗强化机会 | [c4_on_burst](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c4_recovery`<br>四命康复食疗强化 | prepare_action | 康复食疗治疗且有剩余次数，使用已确认触发或期望模式 | 治疗翻倍并回能，或按暴击率计算期望值 | [c4_on_recovery](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c6_grant`<br>六命芭菲备餐 | prepare_action | 六命施放战技 | 刷新六次特级冻霜芭菲机会 | [c6_on_skill](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c6_followup`<br>六命特级冻霜芭菲 | prepare_action | 六命有剩余次数且调用方确认追击就绪 | 消耗一次芭菲机会 | [c6_on_followup](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.inspiration`<br>灵感浸入调味 | action | 突破四，战技或爆发适用命中，队伍有水冰角色 | 按水冰角色人数施加水冰抗性降低 | [apply_inspiration_shred](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.cold_storage`<br>低温冷藏模式厨艺机关 | action | 施放元素战技 | 安排低温冷藏模式厨艺机关持续冰元素攻击，间隔由调用方推进 | [build_effects](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.arkhe`<br>始基力：荒性流涌之刃 | action | 点按施放低温烹饪且流涌之刃冷却就绪；显式动作由调用方执行 arkhe，按帧战斗按上游冷却间隔自动触发 | 造成荒性冰元素范围伤害，视为元素战技伤害 | [build_effects](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.burst_recovery`<br>花刀技法与康复食疗 | action | 施放元素爆发 | 治疗全队；突破一安排康复食疗前台治疗，四命延长持续时间 | [prepare_burst_recovery](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.recovery_heal`<br>康复食疗持续治疗 | action | 突破一且调用方执行康复食疗治疗周期 | 按爱可菲攻击力治疗当前前台角色 | [build_effects](../../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/escoffier/definition.py) |
