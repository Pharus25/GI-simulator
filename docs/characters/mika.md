# character:mika 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:mika.skill`<br>星霜的流旋 | action / battle | 点按或长按施放元素战技「星霜的流旋」 | 点按发射霜流矢、长按发射冰星信标（命中后向周围至多 3 名其他敌人发射冰星破片）造成冰元素伤害，并为全队赋予 12 秒「灵风」状态，提升当前场上角色普通攻击速度；重复施放时移除原有灵风与侦明层数 | [cast_skill](../../src/gi_simulator/skills/mika/mechanics.py) |
| `character:mika.burst`<br>苍翎的颂愿 | action / battle | 施放元素爆发「苍翎的颂愿」 | 基于米卡的生命值上限为全队恢复生命值，并施加持续 15 秒的「鹰翎」状态；鹰翎期间当前场上角色普通攻击命中敌人时按间隔为其恢复生命值 | [cast_burst](../../src/gi_simulator/skills/mika/mechanics.py) |
| `character:mika.a1`<br>速射牵制 | buffs / after_hit | 突破一，处于「灵风」状态下，霜流矢额外命中敌人或冰星破片命中敌人 | 产生「侦明」层数（基础上限 3 层），每层使当前场上角色造成的物理伤害提升 10% | [collect_buffs](../../src/gi_simulator/skills/mika/mechanics.py) |
| `character:mika.a4`<br>地貌测绘 | on_party_damage | 突破四，同时处于「鹰翎」与「灵风」状态下的当前场上角色攻击造成暴击 | 产生 1 层「侦明」效果（单次灵风至多 1 层），并使侦明层数上限提升 1 层 | [on_party_damage](../../src/gi_simulator/skills/mika/mechanics.py) |
| `character:mika.a4_exploration`<br>勘界定标 | note | 固有生活天赋 | 在小地图上显示周围蒙德区域特产位置（当前引擎不模拟探索天赋，仅注释说明） | [build_effects](../../src/gi_simulator/skills/mika/mechanics.py) |
| `character:mika.c1`<br>遇合的因缘 | battle | 解锁一命，「灵风」持续期间 | 「鹰翎」状态恢复生命值的间隔降低，降低比例等同于灵风提供的攻击速度提升比例 | [battle_adapter](../../src/gi_simulator/skills/mika/battle.py) |
| `character:mika.c2`<br>伴行的旅路 | after_hit | 解锁二命且解锁突破一，霜流矢首次命中或冰星信标命中敌人 | 产生 1 层「侦明」效果 | [on_hit_effects](../../src/gi_simulator/skills/mika/mechanics.py) |
| `character:mika.c4`<br>晴霜的祝念 | battle / action | 解锁四命，米卡自己的「鹰翎」为队伍角色进行治疗 | 为米卡恢复 3 点元素能量，单次苍翎的颂愿至多触发 5 次 | [battle_adapter](../../src/gi_simulator/skills/mika/battle.py) |
| `character:mika.c6`<br>依随的策援 | buffs | 解锁六命，处于「灵风」状态下的当前场上角色造成物理伤害 | 侦明层数上限额外提升 1 层（需解锁突破一），且物理伤害的暴击伤害提高 60% | [collect_buffs](../../src/gi_simulator/skills/mika/mechanics.py) |
