# character:vesna 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:vesna.stellar_enable`<br>星耀祝礼·散华序饰 | reaction_capabilities / prepare_reaction_damage | 薇斯纳在队伍中 | 冰扩散转为星扩散；按薇斯纳攻击力提升星扩散基础伤害，至多 14%；只进入辉映·星扩散 | [prepare_reaction_damage](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.mode`<br>巡风列装 | action | 不处于巡风列装时施放元素战技 | 风元素伤害，进入十五秒巡风列装并获得两层剑气；清除整肃 | [enter_mode](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.pinion`<br>风翎 | action | 巡风列装中普攻、重击、下落攻击 | 攻击转为风元素；唤出风翎造成风元素伤害并恢复剑气（六次一层，至多三层） | [build_effects](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.windborne`<br>翔风剑 | action | 巡风列装中再次施放元素战技且有剑气 | 消耗一层剑气；境界逐次提升至三阶，二、三阶唤出灵剑；三阶施放三次（一命四次）后退出 | [cast_windborne](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.burst`<br>致礼·献予女皇陛下 | action | 施放元素爆发 | 灵剑造成风元素伤害并获得一层剑气（突破一另获得一层整肃） | [build_effects](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.blade_swirl`<br>灵剑星扩散 | before_hit | 薇斯纳处于辉映·星扩散时灵剑命中 | 改为星扩散反应伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.a1`<br>仪典·春之行列 | action / before_hit | 突破一，施放翔风剑或元素爆发 | 获得一层二十秒整肃（各自计时，至多六层）；灵剑伤害每层 +10%；施放战技或退场时清除 | [apply_hit_modifiers](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.a4`<br>理典·冬之凯风 | buffs | 突破四，处于辉映·星扩散 | 每名冰或风元素队员攻击力 +6%，其他队员元素精通 +25；四命三倍 | [collect_buffs](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.c1`<br>送冬的华宴 | action / prepare_reaction_damage | 一命 | 三阶翔风剑可施放四次，首次不消耗剑气；巡风列装中星扩散伤害 +20% | [cast_windborne](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.c2`<br>迎春的轮舞 | action / buffs | 二命且解锁突破一 | 进入巡风列装时获得最大层数整肃；整肃满层时攻击力 +40% | [collect_buffs](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.c6`<br>不移的赤忱 | action / prepare_reaction_damage | 六命，施放三阶翔风剑后五秒内点按普攻或战技 | 翔风剑·变移：攻击力 150% 风伤与 200% 灵剑（巡风列装中追加风翎）；星扩散擢升 20% | [build_effects](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.particles`<br>操典·制胜有道产球 | battle | 战技、风翎、翔风剑、灵剑、元素爆发或翔风剑·变移命中，且产球冷却已结束 | 产生 1 个风元素微粒，进入 2.5 秒共用冷却 | [resolved](../../src/gi_simulator/skills/vesna/battle.py) |
| `character:vesna.expire`<br>薇斯纳状态到期 | expiry | 巡风列装、整肃层、六命窗口结束或退场 | 清除对应状态；退出巡风列装时清除剑气 | [expire_vesna](../../src/gi_simulator/skills/vesna/mechanics.py) |
| `character:vesna.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/vesna/definition.py) |
