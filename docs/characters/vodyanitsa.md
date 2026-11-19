# character:vodyanitsa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:vodyanitsa.song_burst`<br>遥久之歌爆发强化 | before_hit | 遥久之歌生效期间自身元素爆发命中 | 添加元素爆发伤害加成 | [apply_song_burst_bonus](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.song_charge`<br>领唱与重唱 | before_hit | 突破四，有次数且伤害类型、前后台位置与风旋形态适用 | 消耗一次，按超出生命值阈值的部分追加基础伤害 | [consume](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c1_spotlight`<br>聚光灯下的水华 | after_healing | 一命，遥久之歌治疗完成治疗 | 赋予全队基于施放者生命上限的攻击力加成 | [grant_spotlight_attack](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c4_hp_layer`<br>四命生命上限层数 | after_healing | 四命，治疗前目标生命值比例不低于四成 | 新增一层生命上限加成，满三层时替换最早一层 | [grant_healing_hp_layer](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.vortex_create`<br>流荡风旋生成 | on_event | 遥久之歌与突破一生效，收到符合条件的星辉风旋或星扩散事件 | 生成风旋并施加风元素抗性降低 | [create_vortex](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c4_low_health_heal`<br>四命低血量治疗 | healing | 治疗前目标生命值低于四成 | 本次治疗量提高百分之五十 | [apply_low_health_healing](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c2_duet`<br>黑与白的双音 | after_hit | 二命唤春角笛命中 | 刷新五秒双音增益 | [resolve_hit_triggers](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.c6_song`<br>永不落幕的盛歌 | buffs | 六命且遥久之歌生效 | 提供水冰元素伤害加成 | [eternal_song_bonus](../../src/gi_simulator/skills/vodyanitsa/buffs.py) |
| `character:vodyanitsa.resistance_shred`<br>唤春角笛与风旋减抗 | buffs | 唤春角笛命中或流荡风旋生成或引爆 | 施加对应水冰或风元素抗性降低 | [elemental_shred](../../src/gi_simulator/skills/vodyanitsa/buffs.py) |
| `character:vodyanitsa.song_start`<br>遥久之歌开启 | action | 施放元素战技 | 安排唤春角笛与遥久之歌治疗，二命延长九秒 | [start_eternal_song](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.song_charge_grant`<br>领唱重唱备歌 | action | 突破四施放元素战技 | 获得前台领唱与后台重唱次数，各自独立消耗 | [start_eternal_song](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.vortex_detonate`<br>流荡风旋引爆 | on_event | 存在流荡风旋且调用方确认引爆 | 风旋进入余辉并刷新风元素抗性降低 | [detonate_vortex](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.radiance_extension`<br>辉映延长 | on_event | 突破一且遥久之歌生效，收到进入辉映事件 | 延长事件来源角色的辉映四秒 | [extend_radiance](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.stellar_modifier`<br>星扩散强化 | prepare_reaction_damage / on_event | 自动星扩散伤害或旧外部报告，按前后台、风旋与命座状态判断 | 领唱重唱附加基础伤害，二命增加暴伤，六命增加擢升 | [stellar_modifier](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.window_expire`<br>沃雅妮莎效果到期 | expiry | 调用方确认指定窗口或独立生命层数到期 | 清除对应状态或减抗，领唱重唱按独立期限保留 | [expire_vodyanitsa](../../src/gi_simulator/skills/vodyanitsa/mechanics.py) |
| `character:vodyanitsa.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/vodyanitsa/definition.py) |
