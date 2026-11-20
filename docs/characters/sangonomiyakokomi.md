# character:sangonomiyakokomi 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:sangonomiyakokomi.passive`<br>庙算无遗 | buffs | 常驻 | 治疗加成提高百分之二十五，暴击率降低百分之一百 | [collect_buffs](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.jellyfish`<br>化海月 | action | 施放海月之誓 | 召唤化海月：立即并周期性地造成水元素伤害、治疗当前场上角色（持续效果锁定召唤时的面板）；重新施放替换旧的化海月 | [summon_jellyfish](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.garment`<br>仪来羽衣 | action | 施放海人化羽 | 造成基于生命值上限的水元素伤害，并进入十秒仪来羽衣；退场时解除 | [start_garment](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.garment_damage`<br>仪来羽衣·伤害提升 | before_hit | 仪来羽衣期间，珊瑚宫心海的普通攻击、重击或化海月伤害 | 按爆发等级追加生命值上限比例的基础伤害 | [apply_garment_damage](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.garment_heal`<br>仪来羽衣·命中治疗 | after_hit | 仪来羽衣期间，普通攻击或重击命中敌人（每次动作一次） | 治疗全队，回复量基于珊瑚宫心海的生命值上限 | [garment_heal](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.a1`<br>匣中玉栉 | action | 突破一，施放海人化羽时自己的化海月仍在场 | 重置化海月的存在时间 | [refresh_jellyfish](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.a4`<br>真珠御呗 | before_hit | 突破四，仪来羽衣期间的普通攻击与重击 | 追加相当于治疗加成百分之十五的生命值上限比例基础伤害 | [apply_garment_damage](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.c1`<br>决水于溪 | action | 一命，仪来羽衣期间的普通攻击第三段 | 额外一只游鱼造成生命值上限百分之三十的水元素伤害（不视为普通攻击） | [build_effects](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.c2`<br>波起云海 | modify_healing | 二命，化海月或仪来羽衣治疗生命值不高于百分之五十的角色 | 回复量追加生命值上限的百分之四点五（化海月）或百分之零点六（仪来羽衣） | [apply_c2](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.c4`<br>月摄千川 | battle | 四命，按帧战斗中仪来羽衣期间普通攻击命中 | 恢复零点八点元素能量，每零点二秒至多一次（不模拟攻击速度提升） | [resolved](../../src/gi_simulator/skills/kokomi/battle.py) |
| `character:sangonomiyakokomi.c6`<br>珊瑚一心 | after_healing | 六命，仪来羽衣的命中治疗后有生命值不低于百分之八十的角色 | 珊瑚宫心海获得百分之四十水元素伤害加成，持续四秒 | [apply_c6](../../src/gi_simulator/skills/kokomi/mechanics.py) |
| `character:sangonomiyakokomi.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/kokomi/definition.py) |
