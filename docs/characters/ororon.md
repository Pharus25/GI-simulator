# character:ororon 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:ororon.skill`<br>暝色缒索 | action / after_hit | 施放元素战技 | 宿灵球的雷元素伤害（单目标模型只命中一次，一命的额外弹跳不模拟）；命中产生 3 个雷元素微粒 | [build_effects](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.burst`<br>黯声回响 | action / periodic | 施放元素爆发 | 秘仪的雷元素范围伤害，并召唤超音灵眼：9 秒内每秒造成一次音波碰撞伤害 | [build_effects](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.a1_gain`<br>夜翳的通感 | on_event / on_party_damage | 突破一；队伍触发夜魂迸发，或施放战技后 15 秒内其他角色的水 / 雷元素攻击命中（0.3 秒一次，至多 10 次） | 获得 40 / 5 点夜魂值（上限 80 点） | [gain_nightsoul](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.hypersense`<br>显象超感 | on_event / on_party_damage | 突破一；敌人触发感电或月感电，或其他角色造成具有夜魂性质的伤害；拥有至少 10 点夜魂值（1.8 秒一次） | 消耗 10 点夜魂值进入夜魂加持（6 秒），12 帧后造成攻击力 160% 的雷元素伤害（具有夜魂性质） | [trigger_hypersense](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.a4`<br>灵相的触媒 | after_hit / on_party_damage | 突破四，宿灵球命中后 15 秒内当前场上角色的普攻、重击或下落攻击命中（1 秒一次，至多 3 次） | 为该角色恢复 3 点元素能量；欧洛伦在后台时也为欧洛伦恢复 3 点 | [seal_energy](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.c1`<br>林雾间的行迹 | after_hit / before_hit | 一命，突破一，宿灵球命中 | 敌人获得夜暝（12 秒），显象超感对其伤害提升 50%（不含六命的显象超感） | [apply_hit_modifiers](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.c2`<br>藏蜜酒的王蜂 | action / buffs | 二命，施放元素爆发 | 9 秒内雷元素伤害加成提升 8%（额外命中其他敌人的提升在单目标模型中不触发） | [collect_buffs](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.c4`<br>如夜风的谜烟 | action / battle | 四命，施放元素爆发 | 超音灵眼攻击间隔缩短为 45 帧；秘仪命中时恢复 8 点元素能量 | [after_hit](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.c6`<br>致深泉的颂赞 | action / buffs | 六命，突破一 | 触发显象超感后当前场上角色攻击力提升 10%（9 秒，至多 3 层，各层独立计时）；施放元素爆发时触发一次 200% 伤害的显象超感 | [collect_buffs](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.expire`<br>欧洛伦状态到期 | expiry | 各窗口与限频到期 | 结束夜魂加持、战技后窗口、灵相之印、夜暝、灵式超感，恢复各限频 | [expire_ororon](../../src/gi_simulator/skills/ororon/mechanics.py) |
| `character:ororon.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/ororon/definition.py) |
