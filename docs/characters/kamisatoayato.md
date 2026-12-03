# character:kamisatoayato 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kamisatoayato.skill`<br>神里流·镜花 | action / after_damage_phase / battle adapter | 施放元素战技进入泷廻鉴花状态（持续 6 秒，退场解除；期间无法施放重击与下落攻击） | 将普通攻击转为 3 段水元素范围伤害的瞬水剑（无法被附魔覆盖，1U、标准附着冷却，命中每 1.9 秒产 1～2 个水元素微粒）；同时留下的水影于延迟后（默认 35 帧，可由 skill[illusion_delay=N] 设为 35～360 帧）破裂造成 1U 水元素战技伤害 | [build_effects](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.namisen`<br>浪闪 | before_hit / after_hit | 泷廻鉴花期间瞬水剑攻击命中敌人（每 0.1 秒至多叠加 1 层，初始上限 4 层，二命 5 层；泷廻鉴花结束时消失） | 按当前浪闪层数与神里绫人生命值上限（战技等级倍率 × 层数）提升瞬水剑的基础伤害值（不影响六命额外瞬水剑） | [before_hit](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.burst`<br>神里流·水囿 | action / periodic / battle adapter | 施放元素爆发展开清净之园囿（第 101 帧锁面板，每 0.5 秒降下水花剑，共 36 跳，延迟 38 帧命中） | 每枚水花剑造成 1U 水元素爆发伤害（标准附着冷却）；单目标每 3 跳第 1 跳必中，其余按圆环面积比例 9/44 命中 | [bloomwater_tick](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.burst_buff`<br>神里流·水囿·普通攻击增伤 | periodic | 水囿领域存在期间，每 0.5 秒为当前场上角色刷新增益（持续 1.5 秒 / 90 帧） | 提高场上角色的普通攻击伤害（按爆发等级 11%～20%），命中时读取 | [bloomwater_tick](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.a1`<br>神里流·清泷绕峰 | action / after_damage_phase | 突破一，施放神里流·镜花或水影破裂时 | 施放后立即获得 2 层浪闪；水影破裂时（处于泷廻鉴花状态下）获得等同于叠加上限（4 / 5 层）的浪闪 | [after_damage_phase](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.a4`<br>神里流·破月渐盈 | battle adapter | 突破四，神里绫人处于队伍后台且元素能量低于 40 点 | 每 1 秒（60 帧）为神里绫人恢复 2 点元素能量 | [a4_energy_event](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.c1`<br>镜华风姿 | before_hit | 一命，瞬水剑（含六命额外瞬水剑）命中生命值低于或等于 50% 的敌人（由 KamisatoayatoState.c1_enemy_below_half 显式声明，默认关闭） | 造成的伤害提升 40% | [before_hit](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.c2`<br>世有源泉 | buffs | 二命，浪闪叠加上限提升至 5 层；处于泷廻鉴花状态且至少拥有 3 层浪闪 | 神里绫人的生命值上限提升 50% | [collect_buffs](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.c4`<br>不厌细流 | action / battle adapter | 四命，施放神里流·水囿后 15 秒内 | 队伍中所有角色普通攻击的攻击速度提升 15% | [battle_adapter](../../src/gi_simulator/skills/kamisatoayato/battle.py) |
| `character:kamisatoayato.c6`<br>滥觞无底 | after_hit / battle adapter | 六命，施放神里流·镜花后神里绫人处于场上并以瞬水剑首次命中敌人 | 追加 2 次额外瞬水剑攻击（分别于命中后 20 / 22 帧命中），各自造成 450% 攻击力的 1U 水元素普通攻击伤害（无附着冷却、不受浪闪增益、不产球） | [after_hit](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.expire`<br>神里绫人状态到期 | expiry | 泷廻鉴花、浪闪叠层间隔、水囿领域或四命攻速窗口到期 | 清除或复位对应状态 | [expire](../../src/gi_simulator/skills/kamisatoayato/mechanics.py) |
| `character:kamisatoayato.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成 | 战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/kamisatoayato/definition.py) |
