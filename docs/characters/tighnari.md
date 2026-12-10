# character:tighnari 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:tighnari.wreath_arrow`<br>花筥箭与藏蕴花矢 | action | 二段蓄力重击（charged_attack / hold=2，或处于通塞识状态下瞄准） | 发射 1 枚花筥箭（放箭帧锁面板、独立弱草附着），命中后产生 4 枚藏蕴花矢（命中帧锁面板、4 次 / 2.5 秒弱草附着） | [build_effects](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.skill`<br>识果种雷 | action | 施放元素战技 | 造成草元素范围伤害（命中产 3 或 4 颗草元素微粒，各 50%），并赋予 12 秒通塞识（至多 3 次花筥箭蓄力减少 2.4 秒 / gcsim 142 帧）；嘲讽不模拟 | [build_effects](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.burst`<br>造生缠藤箭 | action | 施放元素爆发（消耗 40 点元素能量） | 发射 6 枚缠藤箭（第 77 帧锁面板），命中后各自产生 1 枚次级缠藤箭（对应初段命中帧锁面板）；12 枚箭矢共用标准 3 次 / 2.5 秒弱草附着 | [build_effects](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.a1`<br>眼识殊明 | action / buffs | 突破一，发射花筥箭后（按帧战斗在放箭后 1 帧生效） | 提纳里元素精通提升 50 点，持续 4 秒 | [collect_buffs](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.a4`<br>诸叶辨通 | before_hit | 突破四，提纳里的重击与造生缠藤箭造成伤害 | 每点实时元素精通使伤害提升 0.06%，至多 60%（命中时按实时精通读取） | [before_hit](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.c1`<br>由根须断定肇始 | buffs | 一命，提纳里的重击（瞄准射击、一段蓄力、花筥箭与藏蕴花矢） | 重击暴击率提高 15% | [collect_buffs](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.c2`<br>由茎干剖析来缘 | buffs / battle | 二命，识果种雷产生识蕴领域（单目标默认敌人位于领域内） | 提纳里获得 20% 草元素伤害加成；领域 8 秒每 0.5 秒续期 6 秒，总计 13.5 秒（810 帧） | [collect_buffs](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.c4`<br>由片叶管窥枯荣 | action / event | 四命，施放造生缠藤箭；或造生缠藤箭触发燃烧、绽放、月绽放、原激化或蔓激化反应 | 施放时全队元素精通提升 60 点，持续 8 秒；触发上述反应时提升至 120 点并刷新持续时间为 8 秒 | [on_event](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.c6`<br>由硕实品论应果 | action / battle | 六命，发射花筥箭 | 花筥箭蓄力时间额外减少 0.9 秒（54 帧，总计最多减至 0 帧），命中后额外产生 1 枚 150% 攻击力倍率且独立弱草附着的藏蕴花矢 | [build_effects](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.expire`<br>状态到期 | expiry | 通塞识（12 秒或消耗 3 次）、眼识殊明（4 秒）或二命识蕴领域加成到期 | 清除对应状态与层数 | [expire_in_place](../../src/gi_simulator/skills/tighnari/mechanics.py) |
| `character:tighnari.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成 | 爆发在 3 命提升三级，战技在 5 命提升三级；总等级封顶 15，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/tighnari/definition.py) |
