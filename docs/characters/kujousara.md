# character:kujousara 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kujousara.skill`<br>鸦羽天狗霆雷召咒 | action / battle | 施放鸦羽天狗霆雷召咒，并在「乌羽护持」期间发射满蓄力瞄准射击 | 获得 18 秒「乌羽护持」；满蓄力命中消耗「乌羽护持」留下乌羽，1.5 秒后引发天狗咒雷·伏造成雷元素伤害并基于基础攻击力提升范围内前台角色攻击力 6 秒（各类天狗咒雷不叠加，后生效覆盖） | [cast_skill](../../src/gi_simulator/skills/kujousara/mechanics.py) |
| `character:kujousara.burst`<br>煌煌千道镇式 | action / battle | 施放煌煌千道镇式 | 降下天狗咒雷·金刚坏并扩散 4 道连续天狗咒雷·雷砾（单目标默认距离下每道命中 2 跳），为范围内前台角色提供与战技相同的攻击力加成 6 秒 | [cast_burst](../../src/gi_simulator/skills/kujousara/mechanics.py) |
| `character:kujousara.a1`<br>不动心 | battle | 突破等级 >= 1 且处于「乌羽护持」状态 | 瞄准射击蓄力时间减少 60%（满蓄力出手帧由 86 帧提前至 50 帧） | [battle_adapter](../../src/gi_simulator/skills/kujousara/battle.py) |
| `character:kujousara.a4`<br>御公仪 | after_hit / battle | 突破等级 >= 4 且天狗咒雷·伏（含二命）命中敌人，每 3 秒至多一次 | 基于九条裟罗非 Extra 元素充能效率，每 100% 为全队所有角色恢复 1.2 点元素能量 | [trigger_a4_energy](../../src/gi_simulator/skills/kujousara/mechanics.py) |
| `character:kujousara.c1`<br>乌眼 | after_hit / battle | 命座 >= 1 且天狗咒雷施加攻击力提升或命中敌人，每 3 秒至多一次 | 鸦羽天狗霆雷召咒冷却时间减少 1 秒 | [battle_adapter](../../src/gi_simulator/skills/kujousara/battle.py) |
| `character:kujousara.c2`<br>鸦羽 | action / battle | 命座 >= 2 且施放鸦羽天狗霆雷召咒 | 在原位置留下较弱的乌羽，引发造成原本 30% 伤害的天狗咒雷·伏（不产球）并施加攻击力加成 | [ambush_c2_damage](../../src/gi_simulator/skills/kujousara/mechanics.py) |
| `character:kujousara.c4`<br>彻证 | action | 命座 >= 4 且施放煌煌千道镇式 | 释放的天狗咒雷·雷砾由 4 道增加至 6 道 | [burst_cluster_strands](../../src/gi_simulator/skills/kujousara/mechanics.py) |
| `character:kujousara.c6`<br>我界 | before_hit | 命座 >= 6，攻击者处于天狗咒雷攻击力提升状态且造成雷元素伤害 | 雷元素伤害的暴击伤害提高 60% | [apply_c6_crit_damage](../../src/gi_simulator/skills/kujousara/mechanics.py) |
