# character:sandrone 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:sandrone.stellar_enable`<br>星耀祝礼·唯理为光 | reaction_capabilities / prepare_reaction_damage | 桑多涅在队伍中 | 超导/冰扩散转为星超导/星扩散；按桑多涅攻击力提升星烁基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.decoding`<br>法洁欧·解算 | action | 重击且未处于功率过载 | 扫射与冷凝射线；射线次数按剩余解算功率空间决定或由 frames / beams 参数指定，结束时累计提升解算功率 | [plan_charged_attack](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.overdrive`<br>功率过载 | action | 解算功率达到 100 | 重击改为间隔更长的冰元素射击；功率降至 50 以下退出 | [change_power](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.power_decay`<br>解算功率降低 | battle | 不处于解算模式；按帧战斗每 0.5 秒，后台三倍 | 解算功率降低，每降低 10 点获得一层改进战术 | [cool_fagio](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.stellar_hits`<br>辉映·星烁转化 | before_hit | 桑多涅处于辉映状态时，冷凝射线、第二枚棱晶弹、负温聚能光束命中 | 改为对应星烁反应伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.a1`<br>悠久的演算机关 | action / before_hit | 突破一；辉映时施放战技且功率超过 50，或辉映时施放爆发 | 第二枚棱晶弹造成原本 400% 伤害；爆发光束按改进战术层数每层 +10% 并清除层数 | [apply_hit_modifiers](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.a4`<br>淑女的行事准则 | buffs | 突破四 | 每 100 点攻击力提高 8 点元素精通，至多 160 点 | [collect_buffs](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.c1`<br>一命 | prepare_reaction_damage | 一命，解算模式期间 | 功率提升速度减半（射线至多 6 次），全队星烁反应伤害提升 30% | [prepare_reaction_damage](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.c2`<br>二命冷凝射线暴伤 | before_hit | 二命，辉映时冷凝射线命中 | 暴击伤害提升 40%，本次解算每次射线再 +20%，至多 3 层 | [apply_hit_modifiers](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.c4`<br>四命协同攻击 | on_reaction_damage | 四命，桑多涅的星烁反应伤害命中，4 秒限频 | 造成攻击力 125% 星超导或 187.5% 星扩散伤害 | [on_reaction_damage](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.c6`<br>六命集束射线 | action / prepare_reaction_damage | 六命，本次解算第三次及之后的冷凝射线 | 额外一段集束射线（辉映时为星烁伤害）；桑多涅的星烁伤害擢升 20% | [plan_charged_attack](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.expire`<br>桑多涅状态到期 | expiry | 改进战术或四命限频结束 | 清除层数或恢复就绪 | [expire_sandrone](../../src/gi_simulator/skills/sandrone/mechanics.py) |
| `character:sandrone.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 普攻在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/sandrone/definition.py) |
