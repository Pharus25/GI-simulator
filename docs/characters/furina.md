# character:furina 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:furina.salon_damage`<br>沙龙成员增伤 | before_hit | 沙龙成员攻击，按生命值高于一半的队友人数与突破四判定 | 提升沙龙成员天赋倍率并添加生命值增伤 | [apply_salon_damage_bonus](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_infusion`<br>万众瞩目附魔 | before_hit | 六命剩余次数内，普通、重击或下落攻击，排除始基力 | 水附魔并增加生命值倍率基础伤害 | [apply_c6_infusion](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare_gain`<br>气氛值获取 | on_health_events | 爆发生效期间发生生命值变化 | 获取气氛值，二命提高获取量并累积溢出生命加成 | [grant_fanfare](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c4_energy`<br>四命回能 | after_hit | 四命沙龙攻击或歌者治疗，已确认五秒间隔且能量未满 | 恢复至多四点元素能量 | [restore_c4_energy](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_consume`<br>万众瞩目命中 | after_hit | 六命有剩余次数且适用攻击命中并通过间隔确认 | 消耗次数，荒性延长治疗窗口，芒性执行扣血 | [c6_after_hit](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare`<br>普世欢腾增益 | buffs | 元素爆发生效期间 | 气氛值分别提供伤害与受治疗加成 | [fanfare_bonus](../../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.c2_overflow`<br>二命溢出生命加成 | buffs | 二命气氛值超过上限且本次读取芙宁娜属性 | 按溢出点数提供生命上限百分比加成 | [overflow_hp_bonus](../../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.a4_salon`<br>无人听的自白 | buffs | 突破四沙龙成员攻击 | 根据施放者生命上限提供战技伤害加成 | [salon_hp_bonus](../../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.salon_summon`<br>孤心沙龙召唤 | action | 施放孤心沙龙 | 按当前芒荒始基力建立沙龙攻击或歌者治疗周期 | [summon_salon](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.singer_interval`<br>无人听的自白治疗间隔 | action | 突破四且芒性施放战技 | 按生命上限缩短歌者治疗间隔 | [summon_salon](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_window`<br>万众瞩目次数 | action | 六命施放战技 | 刷新六次强化攻击与十秒窗口 | [c6_on_skill](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare_window`<br>普世欢腾开启与一命 | after_action | 元素爆发初始伤害结算完成 | 刷新爆发窗口与等级，清空溢出；一命初始一百五十气氛值并提高上限 | [start_fanfare_window](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.arkhe_alignment`<br>始基力切换 | after_action | 重击动作完成 | 切换芒性与荒性 | [toggle_arkhe_alignment](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.overflow_healing`<br>止不住的独舞 | on_health_events | 突破一，其他角色为前台治疗且存在溢出 | 开启四秒全队持续治疗，每两秒按目标生命上限治疗 | [start_overflow_healing](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.salon_health`<br>沙龙与万众瞩目生命消耗 | after_hit | 沙龙成员攻击命中 | 消耗半血以上队友的生命上限百分比，随后统一结算生命变化 | [salon_health_cost](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.window_expire`<br>芙宁娜效果到期 | expiry | 调用方确认对应效果持续时间结束 | 清除指定窗口与其相关状态 | [expire_furina](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_health`<br>万众瞩目扣血与治疗 | after_hit | 万众瞩目适用命中已经消耗一次次数 | 芒性消耗全队当前生命的百分之一；荒性安排持续全队治疗 | [c6_health_effects](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/furina/definition.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `character:furina.salon_damage` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 提升沙龙成员天赋倍率并添加生命值增伤 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.c6_infusion` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 水附魔并增加生命值倍率基础伤害 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.fanfare_gain` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 获取气氛值，二命提高获取量并累积溢出生命加成 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.c4_energy` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 恢复至多四点元素能量 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.c6_consume` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 消耗次数，荒性延长治疗窗口，芒性执行扣血 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.fanfare` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 气氛值分别提供伤害与受治疗加成 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.c2_overflow` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 按溢出点数提供生命上限百分比加成 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.a4_salon` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 根据施放者生命上限提供战技伤害加成 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.salon_summon` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 按当前芒荒始基力建立沙龙攻击或歌者治疗周期 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.singer_interval` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 按生命上限缩短歌者治疗间隔 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.c6_window` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 刷新六次强化攻击与十秒窗口 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.fanfare_window` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 刷新爆发窗口与等级，清空溢出；一命初始一百五十气氛值并提高上限 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.arkhe_alignment` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 切换芒性与荒性 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.overflow_healing` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 开启四秒全队持续治疗，每两秒按目标生命上限治疗 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.salon_health` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 消耗半血以上队友的生命上限百分比，随后统一结算生命变化 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.window_expire` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 清除指定窗口与其相关状态 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.c6_health` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 芒性消耗全队当前生命的百分之一；荒性安排持续全队治疗 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
| `character:furina.talent_levels` | 施放 / 独立沙龙周期 / 生命事件 / 始基力切换 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | 召唤物替换；爆发到期清气氛；C4五秒门控；C6次数和治疗延长 | [test_battle.py](../../tests/test_battle.py): test_furina_c4_energy_once_and_alignment_replacement, test_equipment_timed_triggers_and_expiry |
