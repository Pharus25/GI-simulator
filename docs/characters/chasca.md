# character:chasca 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:chasca.blessing`<br>夜魂加持·恰斯卡 | action / battle | 施放灵缰追影 | 造成共鸣伤害，获得 80 点夜魂值进入夜魂加持（持续消耗；冲刺额外消耗）；普通攻击转为多重瞄准点按，重击转为多重瞄准长按；夜魂值耗尽或再次施放时结束，战技进入冷却；加持期间不能切换角色 | [enter_blessing](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.tap`<br>多重瞄准点按 | action | 夜魂加持期间普通攻击 | 风元素伤害，视为普通攻击伤害（倍率来自战技） | [build_effects](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.magazine`<br>追影弹装填 | action / battle | 夜魂加持期间重击（装填 1～6 枚） | 第四、五、六枚按队伍中火、水、冰、雷元素角色转化为焕光追影弹（每名角色一枚，随机分配）；后装填的先发射；追影弹与焕光追影弹视为重击伤害 | [load_magazine](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.particles`<br>灵缰追影产球 | battle | 每次夜魂加持中首个命中的追影弹 / 焕光追影弹 | 产生 5 个风元素微粒 | [battle_adapter](../../src/gi_simulator/skills/chasca/battle.py) |
| `character:chasca.burst`<br>索魂命袭 | action | 施放元素爆发 | 裂风索魂弹的风元素范围伤害，随后六枚索魂弹；队伍中每名火、水、冰、雷元素角色使两枚转化为对应元素的溢光索魂弹（顺序随机） | [burst_elements](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.a1`<br>子弹的戏法 | action / before_hit | 突破一，队伍中有 1/2/3 种可转化元素 | 33.3%/66.7%/100% 几率使第三枚追影弹转化（附灵转化）；焕光追影弹伤害提升 15%/35%/65% | [spirit_bonus](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.a4`<br>掩护的心意 | on_event / battle | 突破四，队伍触发夜魂迸发 | 60 帧后发射流焰追影弹：追影弹 150% 的风元素伤害；队伍有可转化元素时随机转化为其中一种，改为焕光追影弹 150% 的对应元素伤害；视为重击伤害 | [burning_shell](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.c1`<br>弹匣，躁动的轮盘 | action | 一命，突破一 | 附灵转化几率提高 33.3%（至多 100%）；触发时第二枚追影弹也会转化 | [load_magazine](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.c2`<br>枪口，灼烧的轻烟 | before_hit / after_hit | 二命（焕影之灵一层需要突破一） | 额外获得一层焕影之灵（至多 3 层）；每次多重瞄准首个命中的焕光追影弹追加攻击力 400% 的对应元素范围伤害（重击伤害） | [after_hit](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.c4`<br>星火，瞬息的击发 | after_hit | 四命，溢光索魂弹命中 | 每次命中恢复 1.5 点元素能量；每次施放首个命中追加攻击力 400% 的对应元素范围伤害（重击伤害） | [after_hit](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.c6`<br>相决，斗争的荣光 | battle / before_hit | 六命，突破一 | 多重瞄准蓄力时间缩短；装填转化后的子弹时获得 3 秒「命袭」（3 秒一次），下一次多重瞄准立即完成蓄力（须装填 6 枚），本次追影弹与焕光追影弹的暴击伤害提升 120% | [c6_buff](../../src/gi_simulator/skills/chasca/mechanics.py) |
| `character:chasca.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/chasca/definition.py) |
