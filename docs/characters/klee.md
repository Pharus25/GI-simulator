# character:klee 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:klee.skill`<br>蹦蹦炸弹 | action | 施放元素战技（初始 2 次可用，冷却 20 秒；支持 bounce / mine / mine_delay / release 参数） | 施放时锁面板，按参数结算至多 3 次弹跳与至多 8 枚诡雷的火元素伤害；首次弹跳命中产 4 个火微粒；release=0 时仅触发施放事件供接爆发取消 | [build_effects](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.burst`<br>轰轰火花 | action / battle | 施放元素爆发（冷却 15 秒，消耗 60 能量） | 开启轰轰火花状态（持续至第 746 帧，退场即结束），第 100 帧锁面板并在 6 个波次各造成 3～5 次火元素爆发伤害 | [build_effects](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.a1`<br>砰砰礼物 | before_hit / battle | 突破一，普通攻击或蹦蹦炸弹弹跳命中（触发成功进 5 秒冷却） | 50% 几率获得持续 30 秒的爆裂火花（已有时不刷新）；下次重击消耗爆裂火花，伤害提升 50%（体力不模拟） | [before_own_hit](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.a4`<br>火花无限 | after_hit | 突破四，可莉的重击造成暴击（0.6 秒冷却） | 为队伍中所有角色恢复 2 点元素能量 | [after_own_hit](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.c1`<br>连环轰隆 | battle / action | 一命，普攻、重击、战技或爆发时按递增概率触发（初始 0%、失败 +8%、触发后重置 10%） | 触发时锁面板，造成相当于轰轰火花 120% 的火元素爆发伤害（与爆发共用附着冷却） | [battle_adapter](../../src/gi_simulator/skills/klee/battle.py) |
| `character:klee.c2`<br>破破弹片 | after_hit | 二命，蹦蹦炸弹的诡雷命中敌人 | 使敌人防御力降低 23%，持续 10 秒 | [after_own_hit](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.c4`<br>一触即发 | battle / action | 四命，轰轰火花持续期间退场 | 结束轰轰火花并立即引发 555% 攻击力的火元素范围伤害（2U 火，无附着冷却） | [battle_adapter](../../src/gi_simulator/skills/klee/battle.py) |
| `character:klee.c6`<br>火力全开 | action / battle | 六命，施放轰轰火花及处于轰轰火花持续期间 | 施放后 25 秒内全队获得 10% 火元素伤害加成；持续期间每 3 秒为除可莉外的全队角色恢复 3 点元素能量 | [build_effects](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.expire`<br>可莉状态到期 | expiry | 爆裂火花、轰轰火花或突破四冷却到期 | 清除对应状态或重置冷却 | [expire_klee](../../src/gi_simulator/skills/klee/mechanics.py) |
| `character:klee.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或天赋受队伍等级加成 | 战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/klee/definition.py) |
