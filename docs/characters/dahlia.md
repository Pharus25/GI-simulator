# character:dahlia 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:dahlia.skill`<br>圣浸的礼典 | action | 点按或长按施放圣浸的礼典 | 唤出雾雨秘迹，接触敌人后爆炸，造成水元素范围伤害；按帧战斗中命中产生三个水元素微粒（零点五秒一次） | [build_effects](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.burst`<br>纯耀的祷咏 | action | 施放纯耀的祷咏 | 造成水元素范围伤害；三十一帧后为全队赋予西风之眷（十二秒，四命十五秒），清空并重置祝颂，唤出圣眷护盾（水元素护盾，保护当前场上角色，吸收量基于塔利雅的生命值上限，西风之眷结束时消失） | [cast_burst](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.benison`<br>祝颂 | battle | 西风之眷持续期间，当前场上角色的普通攻击命中敌人（命中计数间隔零点零五秒） | 每命中四次获得一层祝颂；每次西风之眷至多获得四层。获得祝颂时若没有圣眷护盾，三十一帧后消耗一层重新唤出护盾 | [count_normal_hit](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.shield_regen`<br>圣眷护盾 | battle | 西风之眷持续期间圣眷护盾因伤害破碎，且有祝颂 | 二十六帧后消耗一层祝颂重新唤出圣眷护盾，持续到西风之眷结束（剩余时间不足延迟时不唤出） | [regenerate_shield](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.a1`<br>风色柔愿的眷宠 | battle | 突破一，西风之眷持续期间队伍中的角色对敌人触发冻结反应；每八秒至多一次 | 塔利雅获得两层祝颂（计入每次西风之眷四层的上限） | [battle_adapter](../../src/gi_simulator/skills/dahlia/battle.py) |
| `character:dahlia.a4`<br>黠巧欢愉的祈颂 | battle | 突破四，西风之眷持续期间的当前场上角色在上一段普通攻击动画内开始下一段普通攻击（gcsim 的普通攻击状态，首段不加速） | 攻击速度提升：塔利雅每一千点生命值上限提升百分之零点五，至多百分之二十（只缩短普通攻击的衔接帧） | [battle_adapter](../../src/gi_simulator/skills/dahlia/battle.py) |
| `character:dahlia.c1`<br>无瑕之引 | battle | 一命，塔利雅获得祝颂 | 每获得一层恢复二点五点元素能量 | [gain_benison](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.c2`<br>眷怜启应 | buffs | 二命，消耗祝颂重新唤出圣眷护盾后十二秒内，且圣眷护盾存在 | 受圣眷护盾庇护的角色（当前场上角色）护盾强效提升百分之二十五；再次触发时刷新，延续到下一次爆发的护盾 | [collect_buffs](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.c4`<br>众愿的集祷 | action | 四命，施放纯耀的祷咏 | 西风之眷与圣眷护盾的持续时间延长三秒 | [favor_duration](../../src/gi_simulator/skills/dahlia/mechanics.py) |
| `character:dahlia.c6`<br>愿一切欢睦陪伴你 | battle | 六命，西风之眷持续期间的当前场上角色在上一段普通攻击动画内开始下一段普通攻击（gcsim 的普通攻击状态，首段不加速） | 攻击速度额外提升百分之十；倒下复苏不模拟（战斗不计算角色倒下） | [battle_adapter](../../src/gi_simulator/skills/dahlia/battle.py) |
| `character:dahlia.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/dahlia/definition.py) |
