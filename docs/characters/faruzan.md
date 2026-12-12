# character:faruzan 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:faruzan.skill`<br>非想风天 | action / battle | 施放非想风天并在「疾风示现」期间发射蓄力完毕的瞄准射击（1 命至多 2 次） | 第 12 帧获得 18 秒疾风示现并进入 6 秒冷却；本地文本规定蓄力完毕的瞄准射击才消耗次数（gcsim 未蓄满也会消耗）；命中后快照面板并于 33 帧后产生风压坍陷风涡（元素战技伤害），产 2 个风元素微粒（5.5 秒限频）。单目标模型不模拟风涡牵引效果 | [cast_skill](../../src/gi_simulator/skills/faruzan/mechanics.py) |
| `character:faruzan.burst`<br>抟风秘道 | action / battle | 施放抟风秘道 | 第 3 帧耗能 80，第 54 帧命中并施加 4 秒诡风之祸（风元素抗性 -30%）；第 43 帧起每 239 帧（及结束帧）为全队施加 4 秒祈风之赐（风元素伤害加成，按爆发等级）；多面体持续 745 帧（2 命 +360 帧），每 120 帧在三角形顶点轮流释放烈风波，在 gcsim 默认敌人位置 (0, 2.4) 半径 2 下仅第 3 顶点 (0, 1.5) 命中目标 | [cast_burst](../../src/gi_simulator/skills/faruzan/mechanics.py) |
| `character:faruzan.a1`<br>迅捷流风 | battle adjust_timing / resolved | 突破 1：处于「疾风示现」状态，或风压坍陷风涡命中敌人 | 疾风示现下满蓄力瞄准射击出手帧由 86 帧缩短至 49 帧；风压坍陷风涡命中时施加「诡风之祸」 | [battle_adapter](../../src/gi_simulator/skills/faruzan/battle.py) |
| `character:faruzan.a4`<br>七窟遗智 | before_hit | 突破 4：处于「祈风之赐」下的角色使用普攻、重击、下落、战技或爆发造成风元素伤害 | 基于珐露珊基础攻击力的 32% 提高造成的伤害，每 0.8 秒（49 帧）全队至多触发一次；扩散等反应伤害不触发 | [before_hit](../../src/gi_simulator/skills/faruzan/mechanics.py) |
| `character:faruzan.c1`<br>舍径求真 | action / battle | 1 命：处于一次「疾风示现」效果下 | 至多可通过蓄力完毕的瞄准射击释放 2 枚飓烈箭 | [cast_skill](../../src/gi_simulator/skills/faruzan/mechanics.py) |
| `character:faruzan.c2`<br>忘形炼智 | battle | 2 命：施放抟风秘道 | 赫耀多方面体的存在时间延长 6 秒（+360 帧） | [battle_adapter](../../src/gi_simulator/skills/faruzan/battle.py) |
| `character:faruzan.c4`<br>神机明悟 | action / battle resolved | 4 命：风压坍陷产生的风涡命中敌人 | 单目标模型下每次风涡命中为珐露珊恢复 2 点元素能量（多目标至多 4 点，受限于单目标模型仅计 2 点） | [cast_pressurized_collapse](../../src/gi_simulator/skills/faruzan/mechanics.py) |
| `character:faruzan.c6_crit`<br>妙道合真·风伤暴伤 | before_hit / prepare_reaction_damage | 6 命：处于「祈风之赐」下的角色造成风元素伤害 | 风元素伤害的暴击伤害提高 40%（含星扩散风元素伤害） | [before_hit](../../src/gi_simulator/skills/faruzan/mechanics.py) |
| `character:faruzan.c6_collapse`<br>妙道合真·风压坍陷 | on_party_damage / on_reaction_damage | 6 命：处于「祈风之赐」下的当前场上角色造成非 0 伤害（含扩散、感电等反应伤害） | 对敌人施加「风压坍陷」，3 秒（181 帧）全队共享冷却，触发时快照珐露珊面板，33 帧后风涡命中 | [on_party_damage](../../src/gi_simulator/skills/faruzan/mechanics.py) |
