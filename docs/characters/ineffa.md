# character:ineffa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:ineffa.lunar_enable`<br>月兆祝赐·象拟中继 | reaction_capabilities | 伊涅芙在队伍中 | 队伍的感电转为月感电；伊涅芙计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.lunar_base`<br>月感电基础伤害提升 | prepare_reaction_damage | 队伍角色造成月感电伤害（含直接月感电） | 基于伊涅芙攻击力，每 100 点提升 0.7% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.shield`<br>光流屏障护盾 | action | 施放元素战技（二命时元素爆发也为当前场上角色展开） | 展开按攻击力计算的雷元素护盾并发出护盾事件（按帧战斗中受击吸收、可被击破） | [deploy_shield](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.birgitta`<br>薇尔琪塔 | action / periodic | 施放元素战技或元素爆发（爆发移除旧的薇尔琪塔并重新召唤） | 持续 20 秒，每 119 帧放电造成雷元素战技伤害；放电命中可能产生雷元素微粒 | [summon_birgitta](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.a1`<br>频率超限回路 | action | 突破一，薇尔琪塔放电时存在月感电雷暴云 | 额外造成攻击力 65% 的直接月感电伤害 | [birgitta_discharge](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.a4`<br>全相重构协议 | action / buffs | 突破四，施放元素爆发后 20 秒内 | 伊涅芙与当前场上角色元素精通提高，数值为施放爆发时伊涅芙攻击力的 6% | [collect_buffs](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.c1`<br>载流复合 | action / prepare_reaction_damage | 一命，展开光流屏障护盾后 20 秒内 | 队伍的月感电伤害提升，每 100 点伊涅芙攻击力 2.5%，至多 50% | [prepare_reaction_damage](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.c2`<br>惩戒敕谕 | after_hit | 二命，元素爆发命中敌人 | 短暂间隔后造成攻击力 300% 的直接月感电伤害 | [after_own_hit](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.c4`<br>敕谕未至之路 | on_event | 四命，队伍触发月感电反应，4 秒一次 | 伊涅芙恢复 5 点元素能量 | [on_event](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.c6`<br>献予你的明晨 | on_reaction_damage | 六命，载流复合期间雷暴云造成月感电伤害，3.5 秒一次 | 造成攻击力 135% 的直接月感电伤害 | [on_reaction_damage](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.expire`<br>伊涅芙状态到期 | expiry | 护盾、参数重构、载流复合或四命/六命限频结束 | 清除对应状态 | [expire_ineffa](../../src/gi_simulator/skills/ineffa/mechanics.py) |
| `character:ineffa.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/ineffa/definition.py) |
