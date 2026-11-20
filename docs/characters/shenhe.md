# character:shenhe 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:shenhe.quill_grant`<br>冰翎施加 | action | 施放点按或长按元素战技 | 全队各自获得冰翎：点按五次十秒、长按七次十五秒，记录本次战技等级 | [grant_quill](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.quill_consume`<br>冰翎增伤 | before_hit | 持有冰翎次数的角色以普攻、重击、下落、战技或爆发造成冰元素伤害命中 | 追加申鹤当前攻击力乘以冰翎倍率的基础伤害，并消耗该角色一次（六命普攻与重击不消耗） | [apply_quill](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.quill_expire`<br>冰翎到期 | expiry | 调用方确认冰翎持续时间结束 | 清除所有角色剩余的冰翎次数 | [expire_shenhe](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.a4_press`<br>缚灵通真法印·点按 | action | 突破四，点按施放元素战技 | 全队元素战技与元素爆发伤害提高百分之十五，持续十秒 | [grant_a4](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.a4_hold`<br>缚灵通真法印·长按 | action | 突破四，长按施放元素战技 | 全队普攻、重击与下落攻击伤害提高百分之十五，持续十五秒 | [grant_a4](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.burst_field`<br>箓灵领域 | action | 施放元素爆发 | 领域持续期间降低敌人冰与物理抗性，并安排持续冰元素伤害（锁定施放时的面板；领域增益、突破四增伤与减抗实时读取）；二命延长六秒 | [open_burst_field](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.a1_field`<br>大洞弥罗尊法 | buffs | 突破一，箓灵领域存在，且角色为当前场上角色 | 冰元素伤害加成提高百分之十五 | [collect_buffs](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.c2_field`<br>定蒙 | buffs | 二命，箓灵领域存在，且角色为当前场上角色 | 冰元素伤害的暴击伤害提高百分之十五 | [collect_buffs](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.field_expire`<br>箓灵领域到期 | expiry | 调用方确认领域持续时间结束 | 结束突破一与二命的场上角色增益 | [expire_shenhe](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.c1_charges`<br>心斋 | battle | 一命，按帧战斗中施放元素战技 | 元素战技拥有两次可使用次数，冷却依次恢复 | [charges](../../src/gi_simulator/skills/shenhe/battle.py) |
| `character:shenhe.c4_stack`<br>霜霄诀叠层 | before_hit | 四命，冰翎触发增伤（在该次伤害结算之后计入） | 申鹤获得一层霜霄诀，至多五十层，持续六十秒并在获得时刷新 | [apply_quill](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.c4_consume`<br>霜霄诀释放 | action / before_hit | 四命施放元素战技且有霜霄诀层数 | 清除所有层数，本次战技伤害每层提高百分之五 | [consume_mantra](../../src/gi_simulator/skills/shenhe/mechanics.py) |
| `character:shenhe.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/shenhe/definition.py) |
