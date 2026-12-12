# character:furina 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:furina.salon_damage`<br>沙龙成员增伤 | before_hit | 沙龙成员攻击，按生命值高于一半的队友人数与突破四判定 | 提升沙龙成员天赋倍率并添加生命值增伤 | [apply_salon_damage_bonus](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.cast_hp`<br>出手时的生命值上限 | before_hit | 按帧战斗中沙龙成员攻击、荒性泡沫与万众狂欢的伤害命中 | 基础伤害按出手（沙龙成员发动攻击、施放战技或爆发）时的生命值上限计算，其余加成在命中时读取 | [apply_cast_hp](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_infusion`<br>万众瞩目附魔 | before_hit | 六命剩余次数内，普通、重击或下落攻击；始基力攻击只获得十八%生命值加伤，不获得芒性额外加伤 | 水附魔并增加生命值倍率基础伤害 | [apply_c6_infusion](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare_gain`<br>气氛值获取 | on_health_events | 爆发生效期间发生生命值变化 | 获取气氛值，二命提高获取量并累积溢出生命加成 | [grant_fanfare](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c4_energy`<br>四命回能 | after_hit | 四命沙龙攻击或歌者治疗，已确认五秒间隔且能量未满 | 恢复至多四点元素能量 | [restore_c4_energy](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_consume`<br>万众瞩目命中 | after_hit | 六命有剩余次数且适用攻击命中并通过间隔确认 | 消耗次数，荒性延长治疗窗口，芒性执行扣血 | [c6_after_hit](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare`<br>普世欢腾增益 | buffs | 元素爆发生效期间 | 气氛值分别提供伤害与受治疗加成 | [fanfare_bonus](../../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.c2_overflow`<br>二命溢出生命加成 | buffs | 二命气氛值超过上限且本次读取芙宁娜属性 | 按溢出点数提供生命上限百分比加成 | [overflow_hp_bonus](../../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.a4_salon`<br>无人听的自白 | buffs | 突破四沙龙成员攻击 | 根据施放者生命上限提供战技伤害加成 | [salon_hp_bonus](../../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.salon_summon`<br>孤心沙龙召唤 | action | 施放孤心沙龙 | 按当前芒荒始基力建立沙龙攻击或歌者治疗周期 | [summon_salon](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.singer_interval`<br>无人听的自白治疗间隔 | action | 突破四且芒性施放战技 | 按生命上限缩短歌者治疗间隔 | [summon_salon](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_window`<br>万众瞩目次数 | action | 六命施放战技 | 刷新六次强化攻击与十秒窗口 | [c6_on_skill](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare_window`<br>普世欢腾开启与一命 | prepare_action | 施放元素爆发（按帧战斗在第 95 帧，早于初始伤害，gcsim 实测） | 刷新爆发窗口与等级，清空溢出；一命初始一百五十气氛值并提高上限 | [start_fanfare_window](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.arkhe_alignment`<br>始基力切换 | after_action | 重击动作完成 | 切换芒性与荒性 | [toggle_arkhe_alignment](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.overflow_healing`<br>停不了的圆舞 | on_health_events | 突破一，其他角色为前台治疗且存在溢出 | 开启四秒全队持续治疗，每两秒按目标生命上限治疗 | [start_overflow_healing](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.salon_health`<br>沙龙与万众瞩目生命消耗 | after_hit | 沙龙成员攻击命中 | 消耗半血以上队友的生命上限百分比，随后统一结算生命变化 | [salon_health_cost](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.window_expire`<br>芙宁娜效果到期 | expiry | 调用方确认对应效果持续时间结束 | 清除指定窗口与其相关状态 | [expire_furina](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_health`<br>万众瞩目扣血与治疗 | after_hit | 万众瞩目适用命中已经消耗一次次数 | 芒性消耗全队当前生命的百分之一；荒性安排持续全队治疗 | [c6_health_effects](../../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/furina/definition.py) |
