# character:jean 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:jean.skill`<br>风压剑 | action | 施放元素战技（按帧战斗用 skill[hold=N] 指定长按帧数） | 一次风元素伤害；一命长按至少 1 秒时伤害 +40% | [build_effects](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.burst`<br>蒲公英之风 | action | 施放元素爆发 | 风元素爆发伤害与敌人进入领域的出入领域伤害；展开蒲公英领域 | [build_effects](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.field`<br>蒲公英领域 | periodic | 蒲公英领域存在（施放后第 40 帧起 600 帧） | 展开时为全队恢复生命值；之后每秒为当前场上角色持续治疗；消失时敌人离开领域受到出入领域伤害（锁定施放时面板） | [field_tick](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.a1`<br>顺风而行 | after_hit | 突破一，琴的普通攻击命中（50% 几率；按帧战斗抽样，显式接口由调用方确认） | 为全队恢复琴攻击力 15% 的生命值 | [after_own_hit](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.a4`<br>听凭风引 | action | 突破四，施放元素爆发 | 恢复 16 点元素能量（元素能量上限的 20%） | [build_effects](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.c1`<br>流转剑脊的暴风 | before_hit | 一命，风压剑长按至少 1 秒 | 本次风压剑伤害 +40% | [before_own_hit](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.c2`<br>守护众人的坚盾 | battle | 二命，琴在场上时获得元素微粒或元素晶球 | 全队普通攻击攻击速度 +15%，15 秒（按帧战斗） | [battle_adapter](../../src/gi_simulator/skills/jean/battle.py) |
| `character:jean.c4`<br>蒲公英的国土 | action | 四命，蒲公英领域存在 | 敌人风元素抗性 -40%（领域展开起，至领域消失后 1.2 秒） | [build_effects](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.c6`<br>恩眷万民的狮牙 | finalize_action | 六命，蒲公英领域存在，或领域消失后 10 秒内的前 3 次受击 | 当前场上角色受到的伤害 -35% | [reduce_incoming](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.expire`<br>琴状态到期 | expiry | 蒲公英领域消失；六命减伤到期 | 清除领域；六命领域外的减伤次数清零 | [expire_jean](../../src/gi_simulator/skills/jean/mechanics.py) |
| `character:jean.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/jean/definition.py) |
