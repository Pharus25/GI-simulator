# character:chiori 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:chiori.skill`<br>羽袖一触 | build_effects / before_hit | 施放战技（支持 hold=0 点按 / hold=1 长按） | 突进造成上挑攻击岩元素伤害（基于攻击力与防御力），并唤出自动制御人形「袖」定期斩切；存在期间若附近存在或创造岩元素创造物，额外唤出一名「袖」（至多 1 名）；「袖」命中每 3 秒产 1 颗岩微粒（20% 概率 2 颗） | [build_effects](../../src/gi_simulator/skills/chiori/mechanics.py) |
| `character:chiori.a1`<br>量体裁衣 | build_effects / after_hit / before_hit | 解锁突破一并在战技上挑后的短窗口内再次点按战技（织锦）或普攻/超时（裁锦） | 织锦：切换至下一名角色，并施加 8 秒「当意即妙」，场上角色普攻/重击/下落命中时触发「袖」协同攻击（相当于上挑攻击 100% 的战技伤害，每 2 秒至多 1 次，至多 2 次）；裁锦：千织获得 5 秒不可覆盖的岩元素附魔 | [after_hit](../../src/gi_simulator/skills/chiori/mechanics.py) |
| `character:chiori.a4`<br>锦上添花 | on_party_damage / battle_adapter | 解锁突破四且队伍附近角色创造岩元素创造物（或一命队伍有其他岩角色时施放战技） | 千织获得 20% 岩元素伤害加成，持续 20 秒 | [apply_a4_buff](../../src/gi_simulator/skills/chiori/mechanics.py) |
| `character:chiori.burst`<br>二刀之形·比翼 | build_effects / before_hit | 施放元素爆发 | 基于攻击力与防御力造成岩元素范围伤害（按第 91 帧锁定面板） | [build_effects](../../src/gi_simulator/skills/chiori/mechanics.py) |
| `character:chiori.c1`<br>正绢六通 | skill / battle_adapter | 解锁一命 | 「袖」攻击范围提升 50%；若队伍中存在千织以外的岩元素角色，突进结束时直接额外唤出一名「袖」并触发「锦上添花」 | [has_other_geo_member](../../src/gi_simulator/skills/chiori/mechanics.py) |
| `character:chiori.c2`<br>落染五色 | burst / battle_adapter | 解锁二命并施放元素爆发 | 施放爆发后 10 秒内每 3 秒唤出一名「绢」，造成相当于「袖」170% 的岩元素战技伤害后退场 | [battle_adapter](../../src/gi_simulator/skills/chiori/battle.py) |
| `character:chiori.c4`<br>衣裁三礼 | after_hit / battle_adapter | 解锁四命并在触发「量体裁衣」后续效果后的 8 秒内，场上角色普攻/重击/下落命中（每 15 秒至多触发一次） | 每 1 秒至多唤出 1 名「绢」（至多 3 名），造成相当于「袖」170% 的岩元素战技伤害 | [after_hit](../../src/gi_simulator/skills/chiori/mechanics.py) |
| `character:chiori.c6`<br>万理一空 | a1 / before_hit | 解锁六命 | 触发「量体裁衣」后续效果后战技冷却减少 12 秒；此外千织自身普攻伤害提升，提升值相当于自身防御力的 235% | [before_hit](../../src/gi_simulator/skills/chiori/mechanics.py) |
