# character:odette 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:odette.stellar_enable`<br>星耀祝礼·银晓之舞 | reaction_capabilities | 奥黛塔在队伍中 | 队伍的超导/冰扩散转为星超导/星扩散 | [reaction_capabilities](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.stellar_base`<br>星烁基础伤害提升 | prepare_reaction_damage | 队伍角色造成星超导或星扩散伤害 | 基于奥黛塔攻击力，每 100 点提升 0.7% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.double`<br>独舞倒影 | action | 施放元素战技或元素爆发 | 召唤或刷新独舞倒影，交替以拂羽、旋翼舞步造成冰元素伤害 | [summon_double](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.coda`<br>柔板·破晓终奏 | action | 施放战技或爆发后六秒内再次施放元素战技 | 三次冰元素伤害后造成一次星超导（辉映·星扩散时为星扩散）伤害，之后二十秒倒影舞步附带星烁伤害 | [build_effects](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.double_stellar`<br>舞步星烁伤害 | action | 破晓终奏后二十秒内且奥黛塔处于辉映状态 | 拂羽/旋翼舞步额外造成对应星烁伤害 | [build_effects](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.dream`<br>雪鹄之梦 | action / prepare_reaction_damage | 元素爆发最终段命中后二十秒内 | 奥黛塔造成的星烁反应伤害提升；四命时其他角色获得一半 | [prepare_reaction_damage](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.a1_splendor`<br>华彩 | action / prepare_reaction_damage | 突破一，召唤独舞倒影；奥黛塔在后台时每秒向队友转移一层（一命两层） | 每层使持有者的星烁反应伤害提升 15%，倒影退场时清除 | [transfer_in_place](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.a4_glimmer`<br>赤忱者的悲歌 | before_hit | 突破四，奥黛塔造成直接星烁伤害 | 攻击力超过 1000 的部分每 100 点额外造成原本 1.5% 伤害，至多 30% | [apply_a4](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.c1_extra`<br>一命追加星烁 | action | 一命施放破晓终奏 | 共舞结束时追加攻击力 300% 星超导或 450% 星扩散伤害；华彩多两层、转移加速 | [build_effects](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.c2`<br>二命攻击力与减抗 | buffs | 二命，独舞倒影在场 | 每层华彩攻击力 +7%；奥黛塔处于辉映时敌人冰与雷/风抗性 -20% | [collect_buffs](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.c4_strike`<br>四命协同攻击 | on_reaction_damage | 四命，队伍角色造成星烁反应伤害，3.5 秒限频 | 造成攻击力 66% 星超导或 99% 星扩散伤害 | [on_reaction_damage](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.c6_elevation`<br>六命擢升 | prepare_reaction_damage | 六命，独舞倒影在场且持有华彩 | 星烁反应伤害擢升 25%，奥黛塔再擢升 20%；奥黛塔的华彩不再减少 | [prepare_reaction_damage](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.expire`<br>奥黛塔状态到期 | expiry | 倒影、破晓终奏窗口、舞步强化、雪鹄之梦或四命限频结束 | 清除对应状态 | [expire_odette](../../src/gi_simulator/skills/odette/mechanics.py) |
| `character:odette.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/odette/definition.py) |
