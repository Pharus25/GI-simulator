# character:alyosha 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:alyosha.skill`<br>伏袭霆击 | action | 点按或长按施放元素战技 | 造成雷元素伤害（点按与长按倍率不同），对命中的敌人施加弋猎印记；命中产生 5 个雷元素微粒（0.5 秒一次） | [build_effects](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.mark`<br>弋猎印记 | after_hit / battle adapter | 普攻第四段、元素战技或图加林命中（按帧战斗在命中后 6 帧） | 敌人已处于弋猎印记时移除印记并获得猎者之准（未处于猎者之准时层数从 0 开始），否则施加弋猎印记（图加林只激活、不施加）；印记持续 15 秒 | [mark_hit](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.precision`<br>猎者之准 | buffs | 处于猎者之准（15 秒） | 当前场上角色攻击力按战技等级提升（每层） | [collect_buffs](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.burst`<br>守猎进踞 | action / battle adapter | 施放元素爆发 | 持续 14 秒：每 2 秒轰霆猎场造成雷元素范围伤害，图加林随后撕咬造成雷元素伤害并激活弋猎印记 | [battle_adapter](../../src/gi_simulator/skills/alyosha/battle.py) |
| `character:alyosha.a1`<br>惊醒沉睡的林线 | action | 突破一；图加林进行攻击 | 为当前场上角色恢复阿罗夏攻击力 120% 的生命值 | [tugarin_effects](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.a4`<br>告别冬麦与残叶 | buffs | 突破四 | 阿罗夏的元素战技与元素爆发伤害提升，每 1% 元素充能效率提升 0.35%，至多 70%（引擎换算） | [collect_buffs](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.stellar`<br>星赴险域 | prepare_reaction_damage | 阿罗夏处于辉映·星超导（极星辉域中）且处于猎者之准 | 当前场上角色造成的星超导反应伤害提升 20%（每层猎者之准） | [prepare_reaction_damage](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.c1`<br>寒谷轰雷 | battle adapter | 一命；队伍中的角色对敌人触发雷元素相关反应 | 为阿罗夏恢复 15 点元素能量，18 秒一次 | [battle_adapter](../../src/gi_simulator/skills/alyosha/battle.py) |
| `character:alyosha.c2`<br>长嗥远讯 | action | 二命 | 爆发持续时间延长 6 秒；轰霆猎场每次造成伤害后为敌人施加弋猎印记（gcsim 测试结论，不激活已有印记） | [field_effects](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.c4`<br>衔取猎品 | action | 四命；图加林进行攻击 | 为生命值百分比最低的角色恢复阿罗夏攻击力 60% 的生命值 | [tugarin_effects](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.c6`<br>复夺旌幡 | buffs | 六命 | 猎者之准至多叠加 2 层；2 层时当前场上角色元素精通提升 100 点 | [collect_buffs](../../src/gi_simulator/skills/alyosha/mechanics.py) |
| `character:alyosha.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/alyosha/definition.py) |
