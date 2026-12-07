# character:lisa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:lisa.normal_attack`<br>指尖雷暴 | action | 施放普通攻击、重击或下落攻击 | 造成雷元素伤害；普攻至多四段（与点按战技共用附着冷却），普攻或长按战技衔接重击省去 14 帧前摇 | [build_effects](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.skill_press`<br>苍雷·点按 | after_hit | 点按施放元素战技「苍雷」命中敌人（且丽莎在前台） | 造成雷元素伤害，为敌人施加 1 层「引雷」（至多 3 层；不产球） | [on_hit_effects](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.skill_hold`<br>苍雷·长按 | action | 长按施放元素战技「苍雷」 | 根据敌人当前「引雷」层数（0～3 层）造成对应倍率的雷元素范围伤害，命中时清除「引雷」并产生 5 颗雷元素微粒 | [cast_skill_hold](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.burst`<br>蔷薇的雷光 | action | 施放元素爆发「蔷薇的雷光」 | 第 56 帧造成 10% 倍率无附着初始伤害；第 55 帧锁面板，第 119 帧起每 0.5 秒（30 帧）放电 1 次，共 30 次 | [cast_burst](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.a1`<br>电感余震 | after_hit | 突破一，重击命中敌人 | 为敌人附加 1 层「引雷」（至多 3 层） | [on_hit_effects](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.a4`<br>静电场力 | after_hit | 突破四，敌人受到「蔷薇的雷光」放电攻击命中 | 降低敌人 15% 防御力，持续 10 秒（初始伤害不触发） | [on_hit_effects](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.p3`<br>药剂通识 | note | 合成药剂时 | 有 20% 概率返还部分合成材料（非战斗机制，不模拟） | [build_effects](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.c1`<br>无限的电回路 | after_hit | 解锁一命，「苍雷」长按命中敌人 | 每个命中敌人为丽莎恢复 2 点元素能量，至多 10 点（按帧战斗中命中后 24 帧到账） | [on_hit_effects](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.c2`<br>空间电势结界 | action | 解锁二命，长按施放「苍雷」 | 防御力提升 25%，持续 2.1 秒（126 帧）；抗打断能力提升不模拟 | [cast_skill_hold](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.c3`<br>谐振的雷光 | passive | 解锁三命 | 「蔷薇的雷光」技能等级提高 3 级 | [cast_burst](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.c4`<br>如雨的电浆 | note | 解锁四命，「蔷薇的雷光」放电攻击时 | 闪电数量增加至 1～3 道（当前单目标模型固定为 1 道） | [cast_burst](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.c5`<br>等离态的落雷 | passive | 解锁五命 | 「苍雷」技能等级提高 3 级 | [cast_skill_press](../../src/gi_simulator/skills/lisa/mechanics.py) |
| `character:lisa.c6`<br>脉冲的魔女 | battle | 解锁六命，丽莎登场时 | 对附近敌人施加 3 层「引雷」，冷却时间 5 秒（300 帧） | [battle_adapter](../../src/gi_simulator/skills/lisa/battle.py) |
