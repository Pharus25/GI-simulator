# 机制索引

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹用相同的机制标识关联此目录，详见 [解释与追踪](explanation.md)。

## character:escoffier

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:escoffier.c1_cast`<br>一命水冰协奏 | prepare_action | 一命、突破四、四人队伍全为水冰，施放战技或爆发 | 全队获得十五秒冰元素暴击伤害加成 | [c1_on_cast](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c2_grant`<br>二命冷冻甜品备餐 | prepare_action | 二命施放战技 | 获得五次十五秒冷冻甜品增伤机会 | [c2_on_skill](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c2_consume`<br>二命冷冻甜品增伤 | before_hit | 其他前台角色造成适用的冰元素命中且有剩余次数 | 消耗一次，追加爱可菲攻击力百分之二百四十的基础伤害 | [c2_additive_damage](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c4_grant`<br>四命复苏次数 | prepare_action | 四命且突破一，施放元素爆发 | 获得七次复苏强化机会 | [c4_on_burst](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c4_recovery`<br>四命复苏强化 | prepare_action | 复苏治疗且有剩余次数，使用已确认触发或期望模式 | 治疗翻倍并回能，或按暴击率计算期望值 | [c4_on_recovery](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c6_grant`<br>六命芭菲备餐 | prepare_action | 六命施放战技 | 刷新六次特级冻霜芭菲机会 | [c6_on_skill](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.c6_followup`<br>六命特级冻霜芭菲 | prepare_action | 六命有剩余次数且调用方确认追击就绪 | 消耗一次芭菲机会 | [c6_on_followup](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.inspiration`<br>灵感浸渍的调味 | action | 突破四，战技或爆发适用命中，队伍有水冰角色 | 按水冰角色人数施加水冰抗性降低 | [apply_inspiration_shred](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.cold_storage`<br>低温烹饪冷冻柜 | action | 施放元素战技 | 安排冷冻柜持续冰元素攻击，间隔由调用方推进 | [build_effects](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.burst_recovery`<br>即席料理与复苏 | action | 施放元素爆发 | 治疗全队；突破一安排复苏前台治疗，四命延长持续时间 | [prepare_burst_recovery](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.recovery_heal`<br>复苏持续治疗 | action | 突破一且调用方执行复苏治疗周期 | 按爱可菲攻击力治疗当前前台角色 | [build_effects](../src/gi_simulator/skills/escoffier/mechanics.py) |
| `character:escoffier.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../src/gi_simulator/skills/escoffier/definition.py) |

## character:skirk

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:skirk.death_crossing`<br>死河渡断 | before_hit | 突破四，水冰队友命中记录生效且攻击属于指定普攻或爆发 | 按来源人数提升攻击天赋倍率 | [apply_death_crossing_bonus](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.wither_consume`<br>凋尽强化普攻 | before_hit | 七相一闪普通攻击，有凋尽次数并通过零点一秒间隔确认 | 消耗凋尽次数并按吸收裂隙数增伤 | [consume_wither_charge](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.rift_create`<br>虚境裂隙生成 | action | 突破一，调用方确认符合条件的反应与间隔 | 生成一个虚境裂隙，上限三个 | [create_rift](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.rift_absorb`<br>虚境裂隙吸收 | action | 突破一且存在可吸收裂隙 | 吸收全部裂隙，每个恢复八点蛇之狡谋 | [absorb](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c1_blades`<br>一命晶刃 | action | 一命且吸收虚境裂隙 | 按吸收数生成晶刃追击 | [c1_on_absorb](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c2_extinction`<br>二命灭的强化 | action | 二命施放极恶技·灭 | 刷新十二点五秒攻击力加成窗口 | [c2_on_extinction](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_grant`<br>六命极恶技层数 | action | 六命吸收裂隙 | 获得极恶技·斩层数，上限三层 | [c6_on_absorb](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_normal`<br>六命普攻追击 | after_hit | 指定七相一闪普攻命中，有层数并确认触发间隔 | 消耗一层并生成三段追击 | [c6_after_normal_hit](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_burst`<br>六命爆发追击 | action | 六命施放尽，有极恶技·斩层数 | 消耗全部层数并按层数生成追击 | [c6_on_burst](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_counter`<br>六命受击反击 | action | 六命有层数且收到正伤害 | 消耗一层，本次受伤降至两成并生成三段反击 | [c6_on_incoming_hit](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c2_attack`<br>灭的攻击力加成 | buffs | 二命强化窗口生效或追击使用有效快照 | 攻击力提高百分之七十 | [extinction_attack_bonus](../src/gi_simulator/skills/skirk/buffs.py) |
| `character:skirk.c4_attack`<br>四命死河渡断攻击加成 | buffs | 突破四，四命且有死河渡断来源 | 按来源人数提供攻击力百分比加成 | [crossing_attack_bonus](../src/gi_simulator/skills/skirk/buffs.py) |
| `character:skirk.wither`<br>凋尽伤害加成 | buffs | 凋尽普通攻击已确认消耗次数 | 按吸收裂隙数提供普通攻击伤害加成 | [wither_normal_bonus](../src/gi_simulator/skills/skirk/buffs.py) |
| `character:skirk.stance_enter`<br>七相一闪与蛇之狡谋 | action | 正常姿态施放点按或长按战技 | 获得四十五点资源，二命额外十点，进入对应姿态 | [enter_seven_phase_stance](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.wither_window`<br>极恶技·灭与凋尽 | action | 七相一闪姿态有蛇之狡谋，施放灭 | 吸收裂隙并开启十次凋尽强化普攻 | [activate_wither_window](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.ruin_resource`<br>极恶技·尽资源强化 | action | 非七相一闪姿态且蛇之狡谋不少于五十 | 消耗资源，超出五十的部分提高爆发伤害，二命提高上限 | [release_havoc_ruin](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.crossing_source`<br>死河渡断来源刷新 | after_hit | 突破四，其他水冰队友造成对应元素命中 | 记录不同角色来源并刷新二十秒持续时间 | [resolve_hit_triggers](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.team_talent`<br>诸武相授 | skill_level_bonuses | 全队均为水冰角色且包括至少一位水与一位冰角色 | 全队元素战技等级提高一级 | [skill_level_bonuses](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.stance_exit`<br>七相一闪结束 | action | 调用方显式结束当前姿态 | 恢复正常姿态，清除七相一闪对应资源和强化 | [build_effects](../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../src/gi_simulator/skills/skirk/definition.py) |

## character:furina

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:furina.salon_damage`<br>沙龙成员增伤 | before_hit | 沙龙成员攻击，按生命值高于一半的队友人数与突破四判定 | 提升沙龙成员天赋倍率并添加生命值增伤 | [apply_salon_damage_bonus](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_infusion`<br>万众瞩目附魔 | before_hit | 六命剩余次数内，普通、重击或下落攻击，排除始基力 | 水附魔并增加生命值倍率基础伤害 | [apply_c6_infusion](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare_gain`<br>气氛值获取 | on_health_events | 爆发生效期间发生生命值变化 | 获取气氛值，二命提高获取量并累积溢出生命加成 | [grant_fanfare](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c4_energy`<br>四命回能 | after_hit | 四命沙龙攻击或歌者治疗，已确认五秒间隔且能量未满 | 恢复至多四点元素能量 | [restore_c4_energy](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_consume`<br>万众瞩目命中 | after_hit | 六命有剩余次数且适用攻击命中并通过间隔确认 | 消耗次数，荒性延长治疗窗口，芒性执行扣血 | [c6_after_hit](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare`<br>普世欢腾增益 | buffs | 元素爆发生效期间 | 气氛值分别提供伤害与受治疗加成 | [fanfare_bonus](../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.c2_overflow`<br>二命溢出生命加成 | buffs | 二命气氛值超过上限且本次读取芙宁娜属性 | 按溢出点数提供生命上限百分比加成 | [overflow_hp_bonus](../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.a4_salon`<br>无人听的自白 | buffs | 突破四沙龙成员攻击 | 根据施放者生命上限提供战技伤害加成 | [salon_hp_bonus](../src/gi_simulator/skills/furina/buffs.py) |
| `character:furina.salon_summon`<br>孤心沙龙召唤 | action | 施放孤心沙龙 | 按当前芒荒始基力建立沙龙攻击或歌者治疗周期 | [summon_salon](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.singer_interval`<br>无人听的自白治疗间隔 | action | 突破四且芒性施放战技 | 按生命上限缩短歌者治疗间隔 | [summon_salon](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_window`<br>万众瞩目次数 | action | 六命施放战技 | 刷新六次强化攻击与十秒窗口 | [c6_on_skill](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.fanfare_window`<br>普世欢腾开启与一命 | after_action | 元素爆发初始伤害结算完成 | 刷新爆发窗口与等级，清空溢出；一命初始一百五十气氛值并提高上限 | [start_fanfare_window](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.arkhe_alignment`<br>始基力切换 | after_action | 重击动作完成 | 切换芒性与荒性 | [toggle_arkhe_alignment](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.overflow_healing`<br>止不住的独舞 | on_health_events | 突破一，其他角色为前台治疗且存在溢出 | 开启四秒全队持续治疗，每两秒按目标生命上限治疗 | [start_overflow_healing](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.salon_health`<br>沙龙与万众瞩目生命消耗 | after_hit | 沙龙成员攻击命中 | 消耗半血以上队友的生命上限百分比，随后统一结算生命变化 | [salon_health_cost](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.window_expire`<br>芙宁娜效果到期 | expiry | 调用方确认对应效果持续时间结束 | 清除指定窗口与其相关状态 | [expire_furina](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.c6_health`<br>万众瞩目扣血与治疗 | after_hit | 万众瞩目适用命中已经消耗一次次数 | 芒性消耗全队当前生命的百分之一；荒性安排持续全队治疗 | [c6_health_effects](../src/gi_simulator/skills/furina/mechanics.py) |
| `character:furina.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../src/gi_simulator/skills/furina/definition.py) |

## character:vodyanitsa

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:vodyanitsa.song_burst`<br>遥久之歌爆发强化 | before_hit | 遥久之歌生效期间自身元素爆发命中 | 添加元素爆发伤害加成 | [apply_song_burst_bonus](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.song_charge`<br>领唱与合唱 | before_hit | 突破四，有次数且伤害类型、前后台位置与漩涡形态适用 | 消耗一次，按超出生命值阈值的部分追加基础伤害 | [consume](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c1_spotlight`<br>聚光灯下的水华 | after_healing | 一命，疗愈之水完成治疗 | 赋予全队基于施放者生命上限的攻击力加成 | [grant_spotlight_attack](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c4_hp_layer`<br>四命生命上限层数 | after_healing | 四命，治疗前目标生命值比例不低于四成 | 新增一层生命上限加成，满三层时替换最早一层 | [grant_healing_hp_layer](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.vortex_create`<br>流转漩涡生成 | on_event | 遥久之歌与突破一生效，收到符合条件的星芒或星扩散事件 | 生成漩涡并施加风元素抗性降低 | [create_vortex](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c4_low_health_heal`<br>四命低血量治疗 | healing | 治疗前目标生命值低于四成 | 本次治疗量提高百分之五十 | [apply_low_health_healing](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c2_duet`<br>黑与白的双音 | after_hit | 二命谐律号角命中 | 刷新五秒双音增益 | [resolve_hit_triggers](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c6_song`<br>永不落幕的盛歌 | buffs | 六命且遥久之歌生效 | 提供水冰元素伤害加成 | [eternal_song_bonus](../src/gi_simulator/skills/vodyanitsa/buffs.py) |
| `character:vodyanitsa.resistance_shred`<br>谐律与漩涡减抗 | buffs | 号角命中或流转漩涡生成或引爆 | 施加对应水冰或风元素抗性降低 | [elemental_shred](../src/gi_simulator/skills/vodyanitsa/buffs.py) |
| `character:vodyanitsa.song_start`<br>遥久之歌开启 | action | 施放元素战技 | 安排谐律号角与疗愈之水，二命延长九秒 | [start_eternal_song](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.song_charge_grant`<br>领唱合唱备歌 | action | 突破四施放元素战技 | 获得前台领唱与后台合唱次数，各自独立消耗 | [start_eternal_song](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.vortex_detonate`<br>流转漩涡引爆 | on_event | 存在流转漩涡且调用方确认引爆 | 漩涡进入余辉并刷新风元素抗性降低 | [detonate_vortex](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.radiance_extension`<br>辉耀延长 | on_event | 突破一且遥久之歌生效，收到进入辉耀事件 | 延长事件来源角色的辉耀四秒 | [extend_radiance](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.stellar_modifier`<br>星扩散强化 | on_event | 星扩散伤害事件，按前后台、漩涡与命座状态判断 | 领唱合唱附加基础伤害，二命增加暴伤，六命增加擢升 | [describe_stellar_damage](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.window_expire`<br>沃雅妮莎效果到期 | expiry | 调用方确认指定窗口或独立生命层数到期 | 清除对应状态或减抗，领唱合唱按独立期限保留 | [expire_vodyanitsa](../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../src/gi_simulator/skills/vodyanitsa/definition.py) |

## weapon:symphonistofscents

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:symphonistofscents.passive_attack`<br>常驻攻击力 | collect | 始终生效；处于后台时追加攻击力 | 按精炼提供攻击力加成 | [collect_passive_buffs](../src/gi_simulator/equipment/weapons/symphonist_of_scents/mechanics.py) |
| `weapon:symphonistofscents.healing_echo`<br>治疗回响 | healing | 本次行动存在至少一个治疗结果 | 对施放者与各受治疗目标去重，分别赋予3秒攻击力提升 | [grant_healing_echo](../src/gi_simulator/equipment/weapons/symphonist_of_scents/mechanics.py) |

## weapon:azurelight

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:azurelight.skill_window`<br>战技攻击力窗口 | cast | 首次施放元素战技，且不是后续动作 | 刷新持续12秒的攻击力提升窗口；读取窗口内攻击力加成 | [activate_skill_window](../src/gi_simulator/equipment/weapons/azurelight/mechanics.py) |
| `weapon:azurelight.zero_energy`<br>零能量增益 | collect | 武器窗口已激活且当前能量为零 | 追加攻击力与暴击伤害 | [collect_passive_buffs](../src/gi_simulator/equipment/weapons/azurelight/mechanics.py) |

## weapon:splendoroftranquilwaters

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:splendoroftranquilwaters.self_health`<br>自身生命变化 | health | 自身生命实际变化且显式自身触发门控就绪 | 战技增伤叠层至多3层，刷新6秒并消耗门控 | [stack_health_change_bonuses](../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |
| `weapon:splendoroftranquilwaters.teammate_health`<br>队友生命变化 | health | 其他队员生命实际变化且显式队友触发门控就绪 | 生命值提升叠层至多2层，刷新6秒并消耗门控 | [stack_health_change_bonuses](../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |
| `weapon:splendoroftranquilwaters.stack_bonuses`<br>生命与战技叠层 | collect | 读取当前两类独立层数 | 按精炼与层数提供生命值和战技伤害加成 | [collect_passive_buffs](../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |
| `weapon:splendoroftranquilwaters.expiry`<br>叠层到期 | expiry | 显式指定战技或生命叠层窗口到期 | 只清除指定窗口层数并同步生命状态 | [expire_splendor](../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |

## weapon:favoniussword

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:favoniussword.critical_particles`<br>暴击产球 | hit | 装备者在场、命中且暴击、冷却就绪；概率不足100%时须显式判定成功，显式失败始终拒绝 | 生成3个无元素微粒并启动精炼对应冷却 | [trigger_critical_particles](../src/gi_simulator/equipment/weapons/favonius/mechanics.py) |

## weapon:thrillingtalesofdragonslayers

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thrillingtalesofdragonslayers.switch_attack`<br>切人攻击力 | switch | 装备者退场且显式冷却状态就绪 | 为登场角色赋予10秒独占攻击力提升，启动20秒冷却 | [grant_switch_attack](../src/gi_simulator/equipment/weapons/thrilling_tales/mechanics.py) |

## artifact:goldentroupe

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:goldentroupe.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素战技伤害加成20% | [artifact_buffs](../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:goldentroupe.static_4pc`<br>4件套常驻属性 | collect | 至少装备4件 | 元素战技伤害加成25% | [artifact_buffs](../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:goldentroupe.reserve_skill`<br>后台战技加成 | collect | 本次为战技伤害且装备者在后台或登场2秒内 | 额外提供25%元素战技伤害加成 | [collect_passive_buffs](../src/gi_simulator/equipment/artifacts/golden_troupe/mechanics.py) |
| `artifact:goldentroupe.entry_window`<br>登场窗口 | switch | 装备者登场或退场 | 登场刷新2秒近期切人状态，退场清除该状态 | [update_switch_window](../src/gi_simulator/equipment/artifacts/golden_troupe/mechanics.py) |

## artifact:finaleofthedeepgalleries

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:finaleofthedeepgalleries.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 冰元素伤害加成15% | [artifact_buffs](../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:finaleofthedeepgalleries.zero_energy`<br>零能量增益 | collect | 普通攻击或元素爆发伤害、当前能量为零且对应增伤未被禁用 | 对应伤害类型获得60%伤害加成 | [collect_passive_buffs](../src/gi_simulator/equipment/artifacts/finale_of_deep_galleries/mechanics.py) |
| `artifact:finaleofthedeepgalleries.opposite_lockout`<br>异类增伤禁用 | damage | 普通攻击或元素爆发造成正伤害 | 禁用另一类伤害的零能量增伤6秒 | [block_opposite_damage_bonus](../src/gi_simulator/equipment/artifacts/finale_of_deep_galleries/mechanics.py) |

## artifact:tenacityofthemillelith

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:tenacityofthemillelith.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 生命值提升20% | [artifact_buffs](../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:tenacityofthemillelith.skill_hit`<br>战技命中增益 | hit | 元素战技命中且显式0.5秒门控就绪 | 全队获得独占20%攻击力及30%护盾强效，持续3秒 | [trigger_skill_hit](../src/gi_simulator/equipment/artifacts/tenacity/mechanics.py) |

## artifact:scrolloftheheroofcindercity

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:scrolloftheheroofcindercity.nightsoul_energy`<br>夜魂迸发回能 | event | 至少装备2件且收到显式夜魂迸发事件 | 为装备者恢复6点能量 | [restore_nightsoul_energy](../src/gi_simulator/equipment/artifacts/scroll/mechanics.py) |
| `artifact:scrolloftheheroofcindercity.reaction_bonus`<br>反应元素增伤 | event | 装备者触发反应、至少装备4件、反应包含自身元素 | 全队获得反应元素12%增伤15秒；夜魂加持额外28%增伤20秒，两档独立到期 | [grant_reaction_bonuses](../src/gi_simulator/equipment/artifacts/scroll/mechanics.py) |

## artifact:stats

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:stats.main_substats`<br>圣遗物主副词条 | collect | 角色装备了有效圣遗物配置 | 汇总各部位主词条与副词条总量，形成独立属性修饰；元素伤害加成按元素保存 | [artifact_buffs](../src/gi_simulator/equipment/artifacts/stats.py) |
