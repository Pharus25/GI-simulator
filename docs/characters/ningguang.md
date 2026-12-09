# character:ningguang 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:ningguang.normal_star_jade`<br>千金掷 · 普通攻击与星璇 | resolved / after_hit | 凝光在前台施放普通攻击命中敌人（每次普攻发射 2 枚宝石，只赋予 1 枚星璇） | 普通状态下星璇上限为 3 枚；六命爆发期间已有 7 枚时保持不变；退场时清空星璇 | [award_star_jade](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.charged_star_jade`<br>千金掷 · 重击发射星璇 | action / adjust_timing | 施放重击时凝光持有星璇 | 消耗全部星璇发射等量额外宝石（重击伤害类型，2U 岩附着），紧接普攻或重击时省去 15 帧前摇 | [build_effects](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.jade_screen`<br>璇玑屏 | action / sample_cast | 施放元素战技（支持 noscreen=1 参数在施放后 1 帧碎裂） | 造成岩元素范围伤害（第 17 帧锁面板并产 3/4 颗岩微粒，产球冷却 6 秒），展开存在 30 秒的岩元素创造物璇玑屏（同时至多 1 个） | [battle_adapter](../../src/gi_simulator/skills/ningguang/battle.py) |
| `character:ningguang.starshatter`<br>天权崩玉 | action / sample_cast | 施放元素爆发（支持 jade/screen/travel 参数） | 第 0 帧锁面板发射 6 枚宝石；若场上有璇玑屏，摧毁屏风并沿用战技快照于第 154+travel 帧额外发射 6 枚宝石 | [battle_adapter](../../src/gi_simulator/skills/ningguang/battle.py) |
| `character:ningguang.a1`<br>星移势转（突破一） | passive | 拥有星璇时施放重击 | 不消耗体力（本项目不模拟体力消耗，仅作记录说明） | [build_effects](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.a4`<br>储之千日，用之一刻（突破四） | prepare_inputs / on_event | 突破 4 级以上且场上存在璇玑屏时，任意前台角色施放冲刺（模拟穿过璇玑屏） | 当前场上角色获得 12% 岩元素伤害加成，持续 10 秒 | [a4_applied_effect](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.a3_mining`<br>奇石珠宝录（生活天赋） | passive | 探索采集 | 小地图显示矿脉位置（探索类天赋不参与战斗模拟） | [build_effects](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.c1`<br>悬星尽散击云碎（一命） | passive | 解锁第 1 命之座 | 普通攻击命中改为范围伤害（单目标模型下数值与攻击频率不受影响） | [build_effects](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.c2`<br>璇玑合璧镇昆仑（二命） | sample_cast / schedule | 解锁第 2 命之座，璇玑屏碎裂（含替换、noscreen=1 与爆发消耗）且战技在冷却中，距上次触发不少于 6 秒 | 立即清除元素战技的冷却时间 | [battle_adapter](../../src/gi_simulator/skills/ningguang/battle.py) |
| `character:ningguang.c3`<br>星罗宿列天权临（三命） | talent_level | 解锁第 3 命之座 | 天权崩玉技能等级提高 3 级 | [cast_burst](../../src/gi_simulator/skills/ningguang/actions.py) |
| `character:ningguang.c4`<br>攻守易形著神机（四命） | passive | 解锁第 4 命之座 | 璇玑屏附近角色全元素抗性提升 10%（受击端抗性，不模拟输出影响） | [build_effects](../../src/gi_simulator/skills/ningguang/mechanics.py) |
| `character:ningguang.c5`<br>琼屏千扇正天衡（五命） | talent_level | 解锁第 5 命之座 | 璇玑屏技能等级提高 3 级 | [cast_skill](../../src/gi_simulator/skills/ningguang/actions.py) |
| `character:ningguang.c6`<br>七星璨璨凝流光（六命） | action | 解锁第 6 命之座并施放天权崩玉 | 为凝光生成 7 枚星璇（此状态下普攻命中不会将其重置为 3 枚） | [build_effects](../../src/gi_simulator/skills/ningguang/mechanics.py) |
