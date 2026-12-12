# character:lynette 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:lynette.basic_attacks`<br>迅捷礼刺剑 | action | 施放普攻、重击或下落攻击 | 4 段普攻（第 3 段 2 次命中）、2 段重击及下落攻击；与普攻共用标准附着冷却 | [build_effects](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.skill`<br>谜影障身法 | action / battle | 施放点按或长按战技（hold=1~150，整体推迟 hold+34 帧） | 击出谜影突刺造成风元素伤害，命中时产 4 个风微粒（0.6 秒限频）、恢复 25% 生命值上限，并在之后 4 秒内每秒损失当前生命值的 6%；每 10 秒可额外唤出荒性流涌之刃（0 元素量） | [build_effects](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.burst`<br>魔术·运变惊奇 | action / battle | 施放元素爆发，第 14 帧召唤惊奇猫猫盒（持续 12 秒，嘲讽效果在单目标下不模拟） | 造成风元素范围伤害，猫猫盒第 136 帧起每 59 帧造成风元素伤害；接触冰/火/水/雷附着或被我方对应元素攻击（含扩散 5 帧后的范围伤害）命中时转化，之后每 134 帧发射彩练术弹（持续至盒子结束） | [build_effects](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.a1`<br>巧施协同 | action / buffs | 突破等级 >= 1 且施放元素爆发后 10 秒内 | 按队伍元素种类数（1/2/3/4）使全队攻击力提升 8%/12%/16%/20% | [collect_buffs](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.a4`<br>道具完备 | buffs / battle | 突破等级 >= 4 且惊奇猫猫盒发生元素转化后，持续至盒子持续时间结束 | 琳妮特元素爆发伤害提升 15%（命中时读取） | [collect_buffs](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.c1`<br>如影流露的冷刃 | action | 解锁一命，谜影突刺命中带有刺影征标的敌人（单目标模型不模拟） | 生成风涡牵引附近敌人；无伤害数值变化，单目标模型下不模拟 | [build_effects](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.c2`<br>层见叠出的谜象 | action / battle | 解锁二命 | 惊奇猫猫盒发射彩练术弹时额外发射 1 枚（共 2 枚） | [build_effects](../../src/gi_simulator/skills/lynette/mechanics.py) |
| `character:lynette.c4`<br>灵犀默应的配合 | battle | 解锁四命 | 谜影障身法可使用次数增加 1 次（共 2 次） | [battle_adapter](../../src/gi_simulator/skills/lynette/battle.py) |
| `character:lynette.c6`<br>示辨真意的眼 | before_hit / buffs / battle | 解锁六命，施放谜影突刺后 6 秒内 | 获得风元素附魔（普攻、重击、下落）且风元素伤害加成提升 20% | [apply_c6_infusion](../../src/gi_simulator/skills/lynette/mechanics.py) |
