# character:chevreuse 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:chevreuse.skill`<br>近迫式急促拦射 | action | 点按或长按（持有超量装药弹头时长按发射弹头） | 火元素战技伤害；之后 12 秒每 2 秒按生命值上限治疗当前场上角色 | [build_effects](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.ball`<br>超量装药弹头 | on_event | 队伍中的角色触发超载 | 获得 1 枚超量装药弹头（至多 1 枚） | [on_event](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.arkhe`<br>流涌之刃 | battle | 近迫式急促拦射命中（10 秒一次） | 唤出流涌之刃，造成火元素伤害（不附着元素） | [build_effects](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.heal`<br>近迫式急促拦射·治疗 | periodic | 施放近迫式急促拦射 | 每 2 秒按夏沃蕾生命值上限治疗当前场上角色，持续 12 秒 | [heal_tick](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.burst`<br>圆阵掷弹爆轰术 | action | 施放元素爆发 | 爆轰榴弹与 8 枚二重毁伤弹的火元素伤害 | [build_effects](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.a1`<br>协同战法 | reaction_damage | 突破一，队伍只有火、雷元素角色且两者都有；队伍造成超载伤害 | 敌人火、雷元素抗性降低 40%，持续 6 秒 | [on_reaction_damage](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.a4`<br>纵阵武力统筹 | action | 突破四，发射超量装药弹头 | 队伍中的火、雷元素角色攻击力提升（每 1000 点生命值上限 1%，至多 40%），持续 30 秒 | [a4_effects](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.c1`<br>稳固阵线的魄力 | on_event | 一命且满足协同战法，当前场上的其他角色触发超载（10 秒一次） | 该角色恢复 6 点元素能量 | [on_event](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.c2`<br>诱导殉爆的狙击 | battle | 二命，长按施放命中（10 秒一次） | 引发 2 次 120% 攻击力的火元素战技伤害 | [build_effects](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.c4`<br>多重速射的秘诀 | action / battle | 四命，施放元素爆发后 6 秒内 | 长按施放不进入冷却，至多 2 次 | [build_effects](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.c6`<br>终结罪恶的追缉 | periodic | 六命：受到战技治疗；治疗持续 12 秒后 | 获得 20% 火、雷元素伤害加成（8 秒，至多 3 层，独立计时）；全队恢复夏沃蕾生命值上限 10% 的生命值 | [c6_stack](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.expire`<br>夏沃蕾状态到期 | expiry | 一命限频或四命效果结束 | 恢复触发 / 清除四命次数 | [expire_chevreuse](../../src/gi_simulator/skills/chevreuse/mechanics.py) |
| `character:chevreuse.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/chevreuse/definition.py) |
