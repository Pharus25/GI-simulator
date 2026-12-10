# character:noelle 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:noelle.normal_attack`<br>西风剑术·女仆·普通攻击与重击 | action | 施放普通攻击（四段）、旋转重击/终结重击或下落攻击 | 造成对应物理伤害；处于「大扫除」期间转为无法被附魔覆盖的岩元素伤害，且普攻/重击无附着冷却 | [build_effects](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.skill`<br>护心铠 | action | 施放元素战技「护心铠」 | 基于诺艾尔的防御力造成岩元素伤害（第 14 帧命中，不产球），并在施放时基于当时防御力为当前场上角色生成持续 12 秒的岩元素护盾（对全伤害 150% 吸收） | [cast_skill](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.skill_heal`<br>护心铠·命中治疗 | after_hit | 「护心铠」护盾存在期间，诺艾尔的普通攻击或重击命中敌人 | 按技能等级对应几率（一命且处于「大扫除」时为 100%）为全队恢复基于诺艾尔防御力的生命值（按帧战斗使用战斗 RNG 抽样） | [after_hit](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.burst`<br>大扫除 | action | 施放元素爆发「大扫除」 | 第 24、65 帧造成两次岩元素爆发伤害；施放第 0 帧按非 Extra 防御力快照转化为攻击力提升（Extra 属性），并使普攻、重击、下落攻击转为无法被覆盖的岩元素伤害，退场保留 | [cast_burst](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.a1`<br>全心全意 | on_health_events | 突破一，诺艾尔处于队伍后台且当前场上角色生命值跌破 30%（60 秒冷却） | 为当前场上角色生成吸收量等同于诺艾尔防御力 400%、持续 20 秒的岩元素护盾（本地战斗默认无敌方扣血，仅通过健康事件可触发） | [on_health_events](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.a4`<br>干净利落 | battle | 突破四，诺艾尔的普通攻击或重击命中敌人（每 0.1 秒至多计数一次） | 每累计命中 4 次，减少「护心铠」1 秒（60 帧）冷却时间 | [battle_adapter](../../src/gi_simulator/skills/noelle/battle.py) |
| `character:noelle.a3`<br>女仆的态度 | note | 固有天赋，完美烹饪防御类食物 | 有 12% 概率获得 2 倍产出（当前引擎不模拟烹饪系统） | [build_effects](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.c1`<br>支援就交给我吧 | after_hit | 解锁一命，同时处于「大扫除」与「护心铠」状态 | 「护心铠」的生命值回复触发几率提升至 100% | [after_hit](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.c2`<br>旋风女仆 | buffs | 解锁二命 | 诺艾尔的重击伤害提升 15%；重击体力消耗降低 20%（当前引擎不模拟体力消耗） | [collect_buffs](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.c4`<br>之后会扫干净的 | on_event | 解锁四命，「护心铠」效果结束、被击破或被新护心铠覆盖时 | 对周围敌人造成 400% 攻击力的岩元素伤害（视为元素战技伤害，2U 岩元素） | [on_event](../../src/gi_simulator/skills/noelle/mechanics.py) |
| `character:noelle.c6`<br>要一尘不染才行 | action | 解锁六命，施放「大扫除」 | 额外提高诺艾尔防御力 50% 的攻击力；按击杀延长持续时间不模拟（按帧战斗支持 burst[extend=0..10]，默认 10 秒） | [cast_burst](../../src/gi_simulator/skills/noelle/mechanics.py) |
