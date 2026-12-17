# character:neuvillette 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:neuvillette.judgment`<br>衡平推裁 | action | 重击（蓄力完满） | 吸收至多 3 枚源水之滴并治疗，按生命值上限持续造成水元素伤害（8 次） | [judgment](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.drain`<br>衡平推裁·消耗生命值 | action | 衡平推裁期间、生命值高于 50% | 每 0.5 秒消耗 8% 生命值上限 | [judgment_drain](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.droplets`<br>源水之滴 | after_hit | 战技命中、爆发与水瀑命中 | 生成 3 / 3 / 2 / 1 枚源水之滴 | [after_hit](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.thorn`<br>灵息之刺 | action | 施放元素战技，10 秒一次 | 追加一次水元素伤害（芒性） | [build_effects](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.a1`<br>古海孑遗的权柄 | on_event / before_hit | 突破一，队伍触发蒸发、冻结、感电、月感电、绽放、月绽放、水扩散、水结晶或月结晶（各自 30 秒） | 衡平推裁伤害为原本的 110% / 125% / 160% | [apply_hit_modifiers](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.a4`<br>至高仲裁的纪律 | buffs | 突破四，当前生命值超过 30% | 每超出 1% 获得 0.6% 水元素伤害加成，至多 30% | [collect_buffs](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.c1`<br>尊荣的创定 | before_hit | 一命 | 视为常驻一层遗龙之荣（登场即获得；抗打断不模拟） | [glory_stacks](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.c2`<br>律法的命诫 | before_hit | 二命 | 每层遗龙之荣使衡平推裁暴击伤害提升 14% | [apply_hit_modifiers](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.c4`<br>悲悯的冠冕 | on_party_healing | 四命，那维莱特在场上受到治疗（4 秒一次） | 生成 1 枚源水之滴 | [on_party_healing](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.c6`<br>忿怒的报偿 | battle | 六命，衡平推裁期间；衡平推裁命中（2 秒一次） | 剩余不足 1 秒时逐枚吸收源水之滴，每枚延长 1 秒；额外两道各为生命值上限 10% 的洪流（视为衡平推裁伤害） | [battle_adapter](../../src/gi_simulator/skills/neuvillette/battle.py) |
| `character:neuvillette.expire`<br>那维莱特状态到期 | expiry | 源水之滴、遗龙之荣、灵息之刺或四命限频结束 | 清除对应状态 | [expire_neuvillette](../../src/gi_simulator/skills/neuvillette/mechanics.py) |
| `character:neuvillette.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 普通攻击在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/neuvillette/definition.py) |
