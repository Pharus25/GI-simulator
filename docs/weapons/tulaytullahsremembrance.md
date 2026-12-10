# weapon:tulaytullahsremembrance 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:tulaytullahsremembrance.attack_speed`<br>堙没的蓝宝石泪滴·普通攻击速度 | battle | 按帧战斗中装备者在上一段普通攻击动画内开始下一段普通攻击或重击（gcsim 的普通攻击状态，首段不加速） | 普通攻击速度按精炼提升 10%～20%（流浪者等重击按攻速缩放的角色，接在普攻之后的重击同样加速） | [attack_speed](../../src/gi_simulator/equipment/weapons/tulaytullahs_remembrance/battle.py) |
| `weapon:tulaytullahsremembrance.normal_damage`<br>堙没的蓝宝石泪滴·普通攻击增伤 | buffs | 施放元素战技后 14 秒内且处于场上，按层数实时生效（至多 10 层） | 每层提供按精炼提升的普通攻击伤害加成（4.8%～9.6%/层，上限 48%～96%） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/tulaytullahs_remembrance/mechanics.py) |
| `weapon:tulaytullahsremembrance.skill`<br>堙没的蓝宝石泪滴·施放战技重置并开启 | cast | 装备者在场施放元素战技 | 先清除原有层数，再开启 14 秒窗口并每秒叠加 1 层 | [activate_on_skill](../../src/gi_simulator/equipment/weapons/tulaytullahs_remembrance/mechanics.py) |
| `weapon:tulaytullahsremembrance.hit`<br>堙没的蓝宝石泪滴·普攻命中叠层 | hit | 窗口期间普通攻击命中敌人，每 0.3 秒至多一次 | 叠加 2 层（相当于 9.6%～19.2% 普攻增伤），上限 10 层 | [gain_on_normal_hit](../../src/gi_simulator/equipment/weapons/tulaytullahs_remembrance/mechanics.py) |
| `weapon:tulaytullahsremembrance.switch`<br>堙没的蓝宝石泪滴·退场清空 | switch | 装备者退场 | 移除窗口并清除层数 | [clear_on_leave](../../src/gi_simulator/equipment/weapons/tulaytullahs_remembrance/mechanics.py) |
| `weapon:tulaytullahsremembrance.expiry`<br>效果结束 | expiry | 14 秒窗口或 0.3 秒普攻叠层间隔结束 | 移除窗口与层数，或恢复普攻叠层资格 | [expire_tulaytullahs_remembrance](../../src/gi_simulator/equipment/weapons/tulaytullahs_remembrance/mechanics.py) |
