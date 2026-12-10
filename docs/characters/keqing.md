# character:keqing 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:keqing.skill`<br>星斗归位 | action | 无雷楔时施放元素战技（长按瞄准未模拟） | 投出雷楔造成雷元素伤害并留下持续 5 秒的雷楔标记；进入 7.5 秒冷却 | [build_effects](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.skill_recast`<br>星斗归位·斩击 | action | 雷楔存在期间再次施放元素战技（不受战技冷却限制） | 清除雷楔并造成斩击伤害（一命先在起点与终点各造成 50% 攻击力雷元素伤害）；突破一获得雷元素附魔 | [build_effects](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.thunderclap`<br>雷暴连斩 | action | 雷楔存在期间施放重击 | 清除雷楔，与重击同步造成两次雷暴连斩（元素战技伤害） | [build_effects](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.burst`<br>天街巡游 | action | 施放元素爆发 | 造成初始斩击、8 段连斩与最后一击共 10 段雷元素伤害；突破四同时获得暴击率与元素充能效率提升 | [build_effects](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.a1`<br>抵天雷罚 | before_hit | 突破一，雷楔存在期间再次施放星斗归位后 5 秒内（按帧战斗 320 帧） | 普通攻击、重击与下落攻击的物理伤害转为雷元素伤害（可被优先级更高的火元素附魔覆盖） | [before_own_hit](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.a4`<br>玉衡之贵 | buffs | 突破四，施放天街巡游后的 8 秒内 | 刻晴的暴击率 +15%、元素充能效率 +15% | [collect_buffs](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.c1`<br>雷厉 | action | 一命，雷楔存在期间再次施放星斗归位 | 在起点（第 3 帧）与终点（第 16 帧）各造成 50% 攻击力的雷元素战技伤害，与斩击共用附着冷却 | [build_effects](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.c2`<br>苛捐 | battle | 二命，刻晴在场时普通攻击或重击命中受雷元素影响的敌人（触发后 5 秒冷却） | 50% 几率产生 1 个雷元素微粒（按帧战斗） | [roll_hit](../../src/gi_simulator/skills/keqing/battle.py) |
| `character:keqing.c4`<br>调律 | on_event / buffs | 四命，刻晴触发雷元素相关反应后的 10 秒内 | 攻击力 +25% | [on_event](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.c6`<br>廉贞 | action / buffs | 六命，进行普通攻击、重击、施放首段元素战技或元素爆发后的 8 秒内（四项分别独立计时） | 每项激活时提供 6% 雷元素伤害加成，至多 24% | [collect_buffs](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.expire`<br>刻晴状态到期 | expiry | 雷楔、雷元素附魔、突破四、四命或六命任一项到期 | 清除对应状态 | [expire_keqing](../../src/gi_simulator/skills/keqing/mechanics.py) |
| `character:keqing.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或天赋受队伍等级加成 | 爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/keqing/definition.py) |
