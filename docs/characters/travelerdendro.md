# character:travelerdendro 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:travelerdendro.basic_attacks`<br>异邦草翦 | action | 施放普攻、重击或下落攻击 | 5 段普攻、2 段重击及下落攻击；重击第二段按空/荧区分倍率 | [build_effects](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.skill`<br>草缘剑 | action / battle | 施放元素战技 | 在前方造成草元素范围伤害（无附着冷却），命中敌人产生 2 个草元素微粒（50% 概率额外产 1 个） | [build_effects](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.burst`<br>偃草若化 | action / battle | 施放元素爆发，第 54 帧生成草灯莲并锁面板，持续 12 秒（同时仅存在一个） | 第 91 帧起每 90 帧造成草元素伤害；接触队伍水/雷/火附着攻击（受草灯莲独立 ICD 与命中范围限制，含扩散 5 帧后范围伤害）发生一次莲光幻变：水→15 帧起每 90 帧攻击并扩大范围；雷→15 帧起每 54 帧攻击；火→60 帧后造成 2 单位强草激烈爆发伤害（无 ICD）并结束草灯莲 | [build_effects](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.a1`<br>蔓生的埜草 | buffs / battle | 突破等级 >= 1 且草灯莲存在期间 | 每秒获得 1 层莲光遍照（第 0 秒即 1 层，上限 10 层），每 0.3 秒为当前场上角色刷新 1 秒的 6×层数元素精通；切人时移除 | [collect_buffs](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.a4`<br>繁庑的丛草 | before_hit | 突破等级 >= 4 | 每点元素精通使草缘剑伤害提升 0.15%，偃草若化伤害提升 0.1%（命中时按实时精通计算） | [before_hit](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.c1`<br>寄身的倚草 | battle / action | 解锁一命且草缘剑命中敌人 | 为旅行者恢复 3.5 点元素能量（每次施放至多触发一次） | [build_effects](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.c2`<br>健韧的劲草 | action / battle | 解锁二命 | 草灯莲存在时间延长 3 秒（总计 15 秒） | [burst_duration_seconds](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.c4`<br>如饴的蜜草 | battle / action | 解锁四命、突破等级 >= 1 且草灯莲发生莲光幻变 | 立即获得 5 层莲光遍照效果（仍受 10 层上限限制） | [transfig_lamp](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
| `character:travelerdendro.c6`<br>蕴思的霜草 | buffs / battle | 解锁六命且处于莲光遍照效果影响下 | 当前场上角色获得 12% 草元素伤害加成；若草灯莲已发生莲光幻变，额外获得 12% 幻变元素伤害加成（随莲光遍照节奏刷新，切人移除） | [collect_buffs](../../src/gi_simulator/skills/traveler_dendro/mechanics.py) |
