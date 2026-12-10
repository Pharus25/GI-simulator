# character:yelan 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yelan.a1_hp`<br>猜先有方 | buffs | 突破一，按队伍元素类型数量 | 夜兰生命值上限提高百分之六、十二、十八或三十 | [collect_buffs](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.breakthrough`<br>破局 | action | 拥有破局状态时进行满蓄力瞄准射击 | 改为发射破局矢，基于生命值上限造成水元素伤害并消耗破局；按帧战斗中战技命中时按概率重新获得 | [build_effects](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.burst_start`<br>玄掷玲珑 | action | 施放元素爆发 | 初始伤害后十五秒内，当前场上角色普通攻击（每秒一次）与夜兰战技命中时进行三次协同攻击 | [start_burst](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.burst_expire`<br>玄掷玲珑退场 | expiry | 持续时间结束或重新施放元素爆发 | 结束协同攻击与突破四增伤 | [expire_yelan](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.a4_bonus`<br>妙转随心 | buffs | 突破四，玄掷玲珑存在，角色为当前场上角色 | 伤害提高百分之一，之后每秒再提高百分之三点五，至多百分之五十 | [collect_buffs](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.c2_arrow`<br>入彀者，多多益善 | action | 二命，协同攻击且一点八秒内未发射 | 额外发射一枚生命值上限百分之十四的水箭 | [build_effects](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.c1_charges`<br>与谋者，以局入局 | battle | 一命，按帧战斗中施放元素战技 | 元素战技拥有两次可使用次数，冷却依次恢复 | [charges](../../src/gi_simulator/skills/yelan/battle.py) |
| `character:yelan.c4_hp`<br>诓惑者，接树移花 | action / buffs | 四命，络命丝爆发命中（单目标标记一名敌人） | 全队生命值上限每次标记提高百分之十，持续二十五秒，至多百分之四十 | [collect_buffs](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.c6_mastermind`<br>运筹帷幄 | action / before_hit | 六命施放元素爆发后二十秒内，至多五枚箭矢 | 普通攻击改为发射破局矢，视为重击伤害，伤害为破局矢的百分之一百五十六 | [apply_mastermind](../../src/gi_simulator/skills/yelan/mechanics.py) |
| `character:yelan.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/yelan/definition.py) |
