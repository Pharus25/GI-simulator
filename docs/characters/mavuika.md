# character:mavuika 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:mavuika.skill`<br>称名之刻 | action | 点按（焚曜之环）或长按（驰轮车） | 火元素伤害，夜魂值恢复至上限并进入夜魂加持 | [build_effects](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.skill_recast`<br>称名之刻·再次施放 | action / battle | 夜魂加持中且战技处于冷却（skill_recast）；再次施放冷却 60 帧，长按战技第 24 帧、驰轮车中点按时也开始计算 | 焚曜之环与驰轮车互相切换，不造成伤害、不恢复夜魂值；切回焚曜之环时重新计时 | [build_effects](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.ring`<br>焚曜之环 | battle | 焚曜之环形态的夜魂加持 | 每 2 秒造成一次火元素伤害并消耗 3 点夜魂值 | [build_effects](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.bike`<br>驰轮车 | action | 驰轮车形态的夜魂加持 | 普通攻击转为驰轮车普攻（五段火元素伤害，每段消耗 1 点夜魂值）；退场时切回焚曜之环 | [build_effects](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.bike_dash`<br>驰轮车冲刺 | action / battle | 驰轮车形态的夜魂加持中冲刺 | 消耗 10 点夜魂值，冲刺路径上造成火元素伤害（默认第 6 帧命中）。可用 travel / collision / charge_cancel 参数 | [build_effects](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.bike_charged`<br>驰轮车重击 | action / battle | 驰轮车形态的夜魂加持中重击 | 转圈造成重击循环伤害（同一敌人至少间隔 42 帧），松开时终结；期间夜魂值消耗加快。可用 hold / final 参数续转或终结 | [segment](../../src/gi_simulator/skills/mavuika/flamestrider.py) |
| `character:mavuika.spirit`<br>战意 | on_event / after_hit | 队伍消耗夜魂值；队伍普通攻击命中（0.1 秒一次） | 消耗量转为战意；每次获得 1.5 点战意（上限 200） | [on_event](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.burst`<br>燔天之时 | action | 战意至少 100，消耗全部战意 | 坠日斩与死生之炉：按战意提高坠日斩与驰轮车普攻、重击伤害，期间不消耗夜魂值 | [apply_hit_modifiers](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.a1`<br>炎花献礼 | on_event | 突破一，队伍触发夜魂迸发 | 攻击力提升 30%，持续 10 秒 | [on_event](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.a4`<br>「基扬戈兹」 | buffs | 突破四，施放燔天之时后 20 秒 | 当前场上角色伤害提升（每点战意 0.2%，至多 40%，逐秒降低） | [collect_buffs](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.expire`<br>玛薇卡状态到期 | expiry | 死生之炉、突破一、普攻战意限频结束 | 清除对应状态 | [expire_mavuika](../../src/gi_simulator/skills/mavuika/mechanics.py) |
| `character:mavuika.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/mavuika/definition.py) |
