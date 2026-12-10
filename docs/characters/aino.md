# character:aino 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:aino.moonsign`<br>月兆祝赐·力极演算 | reaction_capabilities | 爱诺在队伍中 | 爱诺计为月兆角色，队伍月兆提升一级（不开启月反应） | [reaction_capabilities](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.skill`<br>妙思捕手 | action | 施放元素战技 | 两段水元素战技伤害 | [build_effects](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.burst`<br>冷静一下鸭 | action / periodic | 施放元素爆发 | 冷静一下鸭间歇发射水弹，造成水元素爆发伤害 | [open_duck](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.a1`<br>模块式高效运作 | action | 突破一，队伍月兆为满辉 | 冷静一下鸭以 0.7 秒间隔发射水弹（附着按独立的 1.8 秒计时） | [open_duck](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.a4`<br>结构化功率提升 | before_hit | 突破四，爱诺造成元素爆发伤害 | 追加元素精通 50% 的基础伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.c1`<br>灰与力场的平衡理论 | action / buffs | 一命，施放元素战技或元素爆发后 15 秒内 | 爱诺与当前场上的其他角色元素精通提升 80 点（不叠加） | [collect_buffs](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.c2`<br>齿轮差分的进位原理 | after_hit | 二命，水冷域持续期间爱诺在后台，当前场上角色的攻击命中，5 秒一次 | 额外一枚水弹：攻击力 25% + 元素精通 100%，视为元素爆发伤害 | [after_hit](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.c4`<br>黄油与猫与供能法则 | after_hit | 四命，元素战技命中，10 秒一次 | 爱诺恢复 10 点元素能量 | [after_hit](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.c6`<br>天才之为构造之责任 | prepare_reaction_damage | 六命，施放元素爆发后 15 秒内，当前场上角色触发感电、绽放或月反应 | 对应反应伤害提升 15%；满辉时额外提升 20% | [prepare_reaction_damage](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.expire`<br>爱诺状态到期 | expiry | 水冷域、一命或六命窗口、二命或四命限频结束 | 清除对应状态 | [expire_aino](../../src/gi_simulator/skills/aino/mechanics.py) |
| `character:aino.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/aino/definition.py) |
