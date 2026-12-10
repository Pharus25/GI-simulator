# character:yaoyao 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yaoyao.normal_attack`<br>颠扑连环枪·普通攻击、重击与下落 | build_effects | 施放普通攻击（四段五击）、重击或下落攻击 | 造成物理伤害 | [build_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.skill`<br>云台团团降芦菔 | build_effects / battle_adapter | 施放元素战技，至多同时存在 2 个月桂·抛掷型 | 第 63 帧召唤月桂·抛掷型并锁定面板，持续 10 秒；第 92 帧起每 60 帧投掷白玉萝卜（13 帧后命中），造成草元素战技伤害（2.5 秒/6 击 ICD，命中产 1 颗草微粒，1.5 秒冷却）并治疗当前场上角色（按帧战斗按 gcsim：投掷时场上角色生命值高于 70% 则砸向敌人，按默认站位炸裂范围覆盖不到角色，不治疗、不触发一命与突破四）；桂子仙机期间改为投掷爆发白玉萝卜 | [build_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.burst`<br>玉颗珊珊月中落 | build_effects / battle_adapter | 施放元素爆发并保持瑶瑶在场（按本地数据持续 5.0 秒；gcsim 为 6.0 秒） | 第 16 帧造成草元素爆发伤害；第 104 / 162 / 221 帧依次召唤至多 3 个月桂·弹跳型并各自锁定面板，投掷爆发白玉萝卜（1.5 秒/6 击 ICD，不产球）治疗全队；移速 +15% 与草元素抗性 +50% 不模拟；退场立即结束桂子仙机并移除月桂·弹跳型 | [build_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.a1`<br>天星漫散（突破一） | battle_adapter | 处于桂子仙机状态且瑶瑶正在冲刺或跳跃 | 每 0.6 秒向敌人投掷 1 枚白玉萝卜（13 帧后命中） | [battle_adapter](../../src/gi_simulator/skills/yaoyao/battle.py) |
| `character:yaoyao.a4`<br>推己及人（突破四） | build_effects / battle_adapter | 白玉萝卜炸裂治疗角色（不含六命大萝卜） | 当前场上角色每秒恢复瑶瑶实时生命值上限 0.8% 的生命值，持续 5 秒（刷新重置计时） | [radish_hit_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.a3`<br>踮脚·蹑影轻踪（生活天赋） | documentation_only | 瑶瑶在队伍中 | 接近晶蝶等部分生物时不惊动（探索类天赋不模拟） | [build_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.c1`<br>妙受琼阁（一命） | build_effects | 一命，白玉萝卜炸裂治疗角色（不含六命大萝卜） | 当前场上角色获得 +15% 草元素伤害加成，持续 8 秒（恢复 15 点体力不模拟） | [radish_hit_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.c2`<br>正思无邪（二命） | build_effects / battle_adapter | 二命，处于桂子仙机状态且白玉萝卜命中敌人（不含六命大萝卜），0.8 秒冷却 | 瑶瑶恢复 3 点元素能量 | [radish_hit_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.c4`<br>爰爰可亲（四命） | build_effects | 四命，施放元素战技或元素爆发 | 基于瑶瑶生命值上限的 0.3% 提升瑶瑶元素精通（Extra 属性，上限 120 点），持续 8 秒 | [apply_c4_buff](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.c6`<br>慈惠仁心（六命） | build_effects / battle_adapter | 六命，月桂·抛掷型每投掷 2 次白玉萝卜后的下一次投掷（每个至多 2 次） | 额外投掷超厉害·大萝卜（20 帧后命中），沿用月桂面板造成 75% 攻击力草元素伤害（无伤害类型、无 ICD），并基于瑶瑶实时生命值上限的 7.5% 治疗当前场上角色（不触发一命与突破四） | [build_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
| `character:yaoyao.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到三命或五命 | 三命提升云台团团降芦菔 3 级；五命提升玉颗珊珊月中落 3 级；上限 15 级 | [build_effects](../../src/gi_simulator/skills/yaoyao/mechanics.py) |
