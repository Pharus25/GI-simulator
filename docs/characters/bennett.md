# character:bennett 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:bennett.skill`<br>热情过载 | action | 点按、一段蓄力或二段蓄力施放热情过载 | 点按一次、一段蓄力两次、二段蓄力三次（含最后的爆炸）火元素伤害；突破一冷却缩短百分之二十（按帧战斗） | [adjust_timing](../../src/gi_simulator/skills/bennett/battle.py) |
| `character:bennett.a4`<br>无畏的热血 | battle | 突破四，按帧战斗中班尼特自己受鼓舞领域攻击力加成时施放热情过载 | 冷却时间再减少百分之五十；二段蓄力不会击飞班尼特，动作改用不击飞的帧数据（gcsim） | [adjust_timing](../../src/gi_simulator/skills/bennett/battle.py) |
| `character:bennett.field`<br>鼓舞领域 | action | 施放美妙旅程 | 造成火元素伤害并生成鼓舞领域，领域按固定间隔作用于当前场上角色（锁定施放时的面板）；按帧战斗中每次判定使当前场上角色附着火元素 126 帧，可被以角色为中心的元素转化吸收（gcsim） | [open_field](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.field_attack`<br>鼓舞领域·攻击力加成 | action | 领域判定时当前场上角色生命值高于百分之七十（一命无限制） | 获得基于班尼特基础攻击力的攻击力加成，持续二点一秒（一命追加百分之二十） | [field_tick](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.field_heal`<br>鼓舞领域·治疗 | action | 领域判定（首次除外）时当前场上角色生命值低于百分之七十 | 按班尼特生命值上限恢复生命值 | [field_tick](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.c2`<br>踏破绝境 | buffs | 二命，班尼特的生命值低于百分之七十 | 元素充能效率提高百分之三十 | [collect_buffs](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.c4`<br>热情不灭 | action | 四命，以 skill_hold[hold_c4=1] 施放一段蓄力（在第二段攻击中进行普通攻击） | 额外一次追击，伤害等同于第二段攻击的百分之一百三十五 | [build_effects](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.c6`<br>烈火与勇气 | action | 六命，领域判定时当前场上角色使用单手剑、双手剑或长柄武器并获得攻击力加成 | 火元素伤害加成提高百分之十五 | [field_tick](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.c6_infusion`<br>烈火与勇气·火元素附魔 | before_hit | 六命，持有鼓舞领域攻击力加成的单手剑、双手剑或长柄武器角色的普攻、重击或下落攻击为物理伤害 | 转为火元素伤害（不覆盖角色自身的元素伤害） | [apply_c6_infusion](../../src/gi_simulator/skills/bennett/mechanics.py) |
| `character:bennett.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/bennett/definition.py) |
