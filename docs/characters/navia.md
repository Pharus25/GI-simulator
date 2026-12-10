# character:navia 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:navia.shrapnel`<br>裂晶弹片 | on_event / after_hit | 队伍角色拾取结晶晶片（结晶护盾事件）；队伍触发月结晶（每 1 秒至多一次）；如霰澄天的鸣礼的炮击命中（每 2.4 秒至多一次） | 积攒 1 枚裂晶弹片（至多 6 枚；300 秒持续时间不模拟） | [gain_shrapnel](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.skill`<br>典仪式晶火 | action | 施放元素战技（点按第 11 帧 / 长按第 41 帧射击，2 次可用次数） | 消耗全部裂晶弹片打出 5/7/9/11 枚玫瑰晶弹（单目标全部命中，伤害为基础的 120%/140%/166.6%/200%），超过 3 枚的每枚使本次射击伤害提升 15%；按帧战斗在射击时锁定面板（gcsim）；射击命中产生 3 或 4 个岩元素微粒（各 50%，0.2 秒一次） | [build_effects](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.pull`<br>长按吸取晶片 | battle | 长按元素战技 | 第 12 帧起每 30 帧吸取晶片，在射击前到达的由娜维娅拾取（获得护盾并积攒裂晶弹片） | [pull_shards](../../src/gi_simulator/skills/navia/battle.py) |
| `character:navia.arkhe`<br>流涌之刃 | battle / before_hit | 射击时流涌之刃冷却就绪 | 唤出流涌之刃造成荒性岩元素伤害（视为元素战技伤害，不附着元素），沿用本次射击消耗的裂晶弹片增伤；7 秒冷却 | [apply_hit_modifiers](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.burst`<br>如霰澄天的鸣礼 | action / battle | 施放元素爆发 | 金花礼炮的岩元素范围伤害；施放后 154 帧起 12 秒内支援炮击 17 次（发射时锁定面板，9 帧后命中） | [build_effects](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.a1`<br>不明流通渠道 | action / before_hit | 突破一；元素战技射击后 4 秒内 | 娜维娅的普攻、重击、下落攻击转为无法被覆盖的岩元素伤害，伤害提升 40% | [apply_hit_modifiers](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.a4`<br>互助关系网 | buffs | 突破四；队伍中的火 / 雷 / 冰 / 水元素角色 | 每名使娜维娅攻击力提升 20%，至多 2 层 | [collect_buffs](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.c1`<br>淑女的距离感守则 | action / battle | 一命，元素战技射击 | 每消耗 1 枚裂晶弹片恢复 3 点元素能量、元素爆发冷却缩短 1 秒（至多 3 枚） | [build_effects](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.c2`<br>总指挥的乘胜追击 | before_hit / battle | 二命 | 每消耗 1 枚裂晶弹片使本次射击（及其流涌之刃，gcsim 同）暴击率提升 12%（至多 36%）；射击命中时降下一次支援炮击（每次射击至多一次，视为元素爆发伤害） | [apply_hit_modifiers](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.c4`<br>铭誓者的绝不姑息 | after_hit | 四命，如霰澄天的鸣礼（含支援炮击）命中 | 敌人岩元素抗性降低 20%，持续 8 秒 | [after_hit](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.c6`<br>刺玫会长的灵活手腕 | action / before_hit | 六命，射击消耗的裂晶弹片超过 3 枚 | 超过的每枚使本次射击暴击伤害提升 45%，超过的部分在射击后返还 | [apply_hit_modifiers](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.expire`<br>娜维娅状态到期 | expiry | 各窗口与限频到期 | 结束突破一窗口，恢复炮击与月结晶积攒的限频 | [expire_navia](../../src/gi_simulator/skills/navia/mechanics.py) |
| `character:navia.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/navia/definition.py) |
