# character:xilonen 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:xilonen.blessing`<br>夜魂加持 | action / battle | 施放音火锻淬 | 获得 45 点夜魂值进入夜魂加持，普通攻击转为刃轮巡猎（防御力岩元素伤害） | [enter_blessing](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.samplers`<br>源音采样 | battle | 夜魂加持期间（岩元素采样），或夜魂值达到上限后 15 秒（全部采样） | 附近敌人对应元素抗性降低 | [sampler_effects](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.burst`<br>豹烈律动！ | action | 施放元素爆发 | 岩元素伤害；转化采样至少两枚时「欢兴」治疗当前场上角色，否则「燥烈」追加两次节拍伤害 | [build_effects](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.a1`<br>四境四象回声 | before_hit / after_hit | 突破一，夜魂加持期间的普通攻击与下落攻击 | 转化采样至少两枚：命中获得 35 点夜魂值（0.1 秒一次）；否则伤害提升 30% | [after_hit](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.a4`<br>便携铠装护层 | after_hit / on_event | 突破四，夜魂值达到上限（14 秒一次）；队伍触发夜魂迸发 | 触发一次夜魂迸发；防御力提升 20%，持续 15 秒 | [on_event](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.c1`<br>献予慵眠的休假日 | battle | 一命 | 夜魂值消耗降低 30%，时间限制延长 45%（抗打断不模拟） | [time_limit](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.c2`<br>献予灼原的五重奏 | buffs | 二命，采样激活 | 岩元素采样始终激活；同元素角色获得增伤 / 攻击力 / 生命值 / 暴伤（雷元素回能不模拟） | [collect_buffs](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.c4`<br>献予午后的花之梦 | action / before_hit | 四命，施放音火锻淬 | 全队获得荣花之赐 15 秒：普攻、重击、下落伤害提升希诺宁防御力的 65%，每名角色 6 次 | [apply_c4](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.c6`<br>献予永夜的狂欢舞 | battle / before_hit | 六命，夜魂加持中的希诺宁在场上冲刺、腾跃、普通攻击、下落攻击（15 秒一次） | 永夜的祝福 5 秒：夜魂值不消耗、时间限制顺延；夜魂性质的普攻与下落伤害提升防御力的 300%；每 1.5 秒治疗全队 | [apply_c6](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.expire`<br>希诺宁状态到期 | expiry | 夜魂加持时间限制、采样、突破限频、防御力提升、荣花之赐、永夜的祝福或其限频结束 | 清除对应状态 | [expire_xilonen](../../src/gi_simulator/skills/xilonen/mechanics.py) |
| `character:xilonen.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/xilonen/definition.py) |
