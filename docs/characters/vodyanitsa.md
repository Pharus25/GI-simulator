# character:vodyanitsa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:vodyanitsa.song_burst`<br>遥久之歌爆发强化 | before_hit | 遥久之歌生效期间自身元素爆发命中 | 添加元素爆发伤害加成 | [apply_song_burst_bonus](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.song_charge`<br>领唱与合唱 | before_hit | 突破四，有次数且伤害类型、前后台位置与漩涡形态适用 | 消耗一次，按超出生命值阈值的部分追加基础伤害 | [consume](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c1_spotlight`<br>聚光灯下的水华 | after_healing | 一命，疗愈之水完成治疗 | 赋予全队基于施放者生命上限的攻击力加成 | [grant_spotlight_attack](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c4_hp_layer`<br>四命生命上限层数 | after_healing | 四命，治疗前目标生命值比例不低于四成 | 新增一层生命上限加成，满三层时替换最早一层 | [grant_healing_hp_layer](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.vortex_create`<br>流转漩涡生成 | on_event | 遥久之歌与突破一生效，收到符合条件的星芒或星扩散事件 | 生成漩涡并施加风元素抗性降低 | [create_vortex](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c4_low_health_heal`<br>四命低血量治疗 | healing | 治疗前目标生命值低于四成 | 本次治疗量提高百分之五十 | [apply_low_health_healing](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c2_duet`<br>黑与白的双音 | after_hit | 二命谐律号角命中 | 刷新五秒双音增益 | [resolve_hit_triggers](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c6_song`<br>永不落幕的盛歌 | buffs | 六命且遥久之歌生效 | 提供水冰元素伤害加成 | [eternal_song_bonus](../../src/gi_simulator/skills/vodyanitsa/buffs.py) |
| `character:vodyanitsa.resistance_shred`<br>谐律与漩涡减抗 | buffs | 号角命中或流转漩涡生成或引爆 | 施加对应水冰或风元素抗性降低 | [elemental_shred](../../src/gi_simulator/skills/vodyanitsa/buffs.py) |
| `character:vodyanitsa.song_start`<br>遥久之歌开启 | action | 施放元素战技 | 安排谐律号角与疗愈之水，二命延长九秒 | [start_eternal_song](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.song_charge_grant`<br>领唱合唱备歌 | action | 突破四施放元素战技 | 获得前台领唱与后台合唱次数，各自独立消耗 | [start_eternal_song](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.vortex_detonate`<br>流转漩涡引爆 | on_event | 存在流转漩涡且调用方确认引爆 | 漩涡进入余辉并刷新风元素抗性降低 | [detonate_vortex](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.radiance_extension`<br>辉耀延长 | on_event | 突破一且遥久之歌生效，收到进入辉耀事件 | 延长事件来源角色的辉耀四秒 | [extend_radiance](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.stellar_modifier`<br>星扩散强化 | on_event | 星扩散伤害事件，按前后台、漩涡与命座状态判断 | 领唱合唱附加基础伤害，二命增加暴伤，六命增加擢升 | [describe_stellar_damage](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.window_expire`<br>沃雅妮莎效果到期 | expiry | 调用方确认指定窗口或独立生命层数到期 | 清除对应状态或减抗，领唱合唱按独立期限保留 | [expire_vodyanitsa](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/vodyanitsa/definition.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `character:vodyanitsa.song_burst` | 施放 / 号角与治疗周期 / 外部事件 | 添加元素爆发伤害加成 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.song_charge` | 施放 / 号角与治疗周期 / 外部事件 | 消耗一次，按超出生命值阈值的部分追加基础伤害 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.c1_spotlight` | 施放 / 号角与治疗周期 / 外部事件 | 赋予全队基于施放者生命上限的攻击力加成 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.c4_hp_layer` | 施放 / 号角与治疗周期 / 外部事件 | 新增一层生命上限加成，满三层时替换最早一层 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.vortex_create` | 施放 / 号角与治疗周期 / 外部事件 | 生成漩涡并施加风元素抗性降低 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.c4_low_health_heal` | 施放 / 号角与治疗周期 / 外部事件 | 本次治疗量提高百分之五十 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.c2_duet` | 施放 / 号角与治疗周期 / 外部事件 | 刷新五秒双音增益 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.c6_song` | 施放 / 号角与治疗周期 / 外部事件 | 提供水冰元素伤害加成 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.resistance_shred` | 施放 / 号角与治疗周期 / 外部事件 | 施加对应水冰或风元素抗性降低 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.song_start` | 施放 / 号角与治疗周期 / 外部事件 | 安排谐律号角与疗愈之水，二命延长九秒 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.song_charge_grant` | 施放 / 号角与治疗周期 / 外部事件 | 获得前台领唱与后台合唱次数，各自独立消耗 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.vortex_detonate` | 施放 / 号角与治疗周期 / 外部事件 | 漩涡进入余辉并刷新风元素抗性降低 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.radiance_extension` | 施放 / 号角与治疗周期 / 外部事件 | 延长事件来源角色的辉耀四秒 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.stellar_modifier` | 施放 / 号角与治疗周期 / 外部事件 | 领唱合唱附加基础伤害，二命增加暴伤，六命增加擢升 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.window_expire` | 施放 / 号角与治疗周期 / 外部事件 | 清除对应状态或减抗，领唱合唱按独立期限保留 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
| `character:vodyanitsa.talent_levels` | 施放 / 号角与治疗周期 / 外部事件 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | 遥久之歌与30秒次数分开到期；C2五秒刷新；C4每层六秒独立到期 | [test_battle.py](../../tests/test_battle.py): test_team_two_rounds, test_vodyanitsa_external_events_and_layers |
