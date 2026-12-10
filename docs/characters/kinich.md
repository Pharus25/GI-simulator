# character:kinich 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kinich.blessing`<br>夜魂加持·基尼奇 | action / battle | 施放元素战技（不在夜魂加持中） | 以 0 点夜魂值进入夜魂加持（10 秒，每秒 2 点夜魂值，上限 20 点）；退场或到期时结束，清空夜魂值与噩地 | [enter_blessing](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.loop_shot`<br>环绕射击 | action | 夜魂加持中进行普通攻击 | 两段具有夜魂性质的草元素伤害（视为元素战技伤害），产生 3 点夜魂值 | [build_effects](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.blind_spot`<br>死角区 | battle | 夜魂加持中进入战技或施放迴猎贯鳞炮后产生；环绕射击转入死角区 | 产生 4 点夜魂值并移除死角区（位置与转动按 gcsim 的角度模型，方向固定为默认方向） | [enters_blind_spot](../../src/gi_simulator/skills/kinich/battle.py) |
| `character:kinich.cannon`<br>迴猎贯鳞炮 | action / battle | 夜魂加持中夜魂值达到 20 点时施放元素战技 | 消耗全部夜魂值，造成具有夜魂性质的草元素伤害；每次夜魂加持首次命中产生 5 个草元素微粒 | [build_effects](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.burst`<br>向伟大圣龙致意 | action / battle | 施放元素爆发 | 具有夜魂性质的草元素范围伤害，圣龙阿乔释放 6 次龙息；处于夜魂加持时持续时间延长 1.7 秒 | [build_effects](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.a1`<br>噩地的代价 | after_hit / on_reaction_damage | 突破一；夜魂加持中元素战技命中使敌人陷入噩地；噩地的敌人受到燃烧或烈绽放伤害（0.8 秒一次） | 产生 7 点夜魂值；噩地持续到本次夜魂加持结束 | [on_reaction_damage](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.a4`<br>焰灵的契约 | on_event / before_hit | 突破四；队伍触发夜魂迸发 | 获得一层猎人心得（15 秒，至多 2 层）；施放迴猎贯鳞炮时消耗全部层数，每层使其伤害基于攻击力的 320% 提高（按消耗时的攻击力） | [apply_hit_modifiers](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.c1`<br>七鹦之喙 | before_hit | 一命 | 迴猎贯鳞炮（含六命弹跳）暴击伤害 +100%（移动速度提升不模拟） | [apply_hit_modifiers](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.c2`<br>星虎之掌 | after_hit / before_hit | 二命 | 元素战技命中使敌人草元素抗性 -30%（6 秒）；每次夜魂加持首次迴猎贯鳞炮（含其弹跳）伤害 +100% | [after_hit](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.c4`<br>蜂鸟之羽 | after_hit / before_hit | 四命 | 夜魂加持中环绕射击或迴猎贯鳞炮命中恢复 5 点元素能量（2.8 秒一次）；元素爆发伤害 +70% | [after_hit](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.c6`<br>瑞兽之形 | battle | 六命，迴猎贯鳞炮命中 | 弹跳一次，造成攻击力 700% 的草元素伤害，沿用本次炮击的突破四与二命增强 | [build_effects](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.expire`<br>基尼奇状态到期 | expiry | 各窗口与限频到期 | 结束夜魂加持，清除猎人心得，恢复突破一与四命的限频 | [expire_kinich](../../src/gi_simulator/skills/kinich/mechanics.py) |
| `character:kinich.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/kinich/definition.py) |
