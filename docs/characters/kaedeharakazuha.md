# character:kaedeharakazuha 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kaedeharakazuha.chihayaburu`<br>千早振 | action | 点按或长按施放元素战技 | 造成风元素伤害并腾空，十秒内的下落攻击转为乱岚拨止；清除上次吸收的元素 | [build_effects](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.absorb`<br>元素转化 | battle / explicit | 千早振或流风秋野接触火、水、雷、冰元素（每次施放一次） | 记录吸收的元素；按帧战斗按敌人当前附着与当前场上角色自身的元素（如鼓舞领域的火元素）检查，显式接口由调用方确认 | [absorb_element](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.midare_ranzan`<br>乱岚拨止 | action | 千早振后十秒内进行高空下落攻击 | 下落攻击转为风元素伤害；突破一吸收元素时附加百分之二百攻击力的对应元素下落攻击伤害 | [build_effects](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.field`<br>流风秋野 | action | 施放元素爆发 | 安排五次风元素持续伤害；吸收元素后每次额外造成对应元素伤害 | [build_effects](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.a4_bonus`<br>风物之诗咏 | on_event | 突破四，万叶触发扩散或星扩散 | 按万叶元素精通每点百分之零点零四，使全队对应元素伤害加成提高，持续八秒；不同元素可共存 | [on_swirl](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.c1_cooldown`<br>千山红遍 | battle | 一命 | 千早振冷却时间减少百分之十；施放万叶之一刀时重置千早振冷却 | [adjust_timing](../../src/gi_simulator/skills/kazuha/battle.py) |
| `character:kaedeharakazuha.c2_mastery`<br>山岚残芯 | buffs | 二命，流风秋野存在 | 万叶与当前场上角色元素精通提高二百点（不叠加） | [collect_buffs](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.c4_energy`<br>大空幻法 | action | 四命，元素能量低于四十五点时施放千早振 | 点按恢复三点、长按恢复四点元素能量；不模拟滑翔回能 | [build_effects](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.c6_infusion`<br>血赤叶红 | before_hit | 六命，施放千早振或万叶之一刀后五秒内 | 普攻、重击、下落攻击转为风元素，并按元素精通每点提高百分之零点二伤害 | [apply_c6](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.expire`<br>万叶状态到期 | expiry | 乱岚拨止窗口、流风秋野或六命附魔结束 | 清除对应状态 | [expire_kazuha](../../src/gi_simulator/skills/kazuha/mechanics.py) |
| `character:kaedeharakazuha.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/kazuha/definition.py) |
