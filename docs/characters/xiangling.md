# character:xiangling 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:xiangling.guoba`<br>锅巴 | action | 施放锅巴出击 | 唤出锅巴，存在期间喷火四次造成火元素伤害（锁定锅巴出现时的面板） | [summon_guoba](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.a1`<br>交叉火力 | none | 突破一 | 锅巴喷火距离提高（单目标模拟不影响结果） | [summon_guoba](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.a4`<br>绝云朝天椒 | action | 突破四，锅巴消失时留下辣椒并被当前场上角色拾取（状态 chili_pickup 为真时，默认） | 拾取的角色攻击力提高百分之十，持续十秒 | [pick_up_chili](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.pyronado`<br>旋火轮 | action | 施放旋火轮 | 三段挥舞伤害，之后旋火轮持续造成火元素伤害（锁定施放时的面板）；四命持续时间延长百分之四十 | [open_pyronado](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.c1`<br>外酥里嫩 | action | 一命，锅巴的喷火命中敌人 | 敌人火元素抗性降低百分之十五，持续六秒（在该次伤害之后生效） | [guoba_tick](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.c2`<br>大火宽油 | after_hit | 二命，普通攻击最后一击命中且敌人没有内爆效果 | 两秒后爆炸，造成百分之七十五攻击力的火元素伤害（不属于普通攻击） | [apply_c2](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.c6`<br>大龙卷旋火轮 | action | 六命，旋火轮开始（第一次旋火轮伤害之后）至持续时间结束 | 队伍中所有角色火元素伤害加成提高百分之十五（gcsim 同，锁面板不含此加成） | [start_c6](../../src/gi_simulator/skills/xiangling/mechanics.py) |
| `character:xiangling.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/xiangling/definition.py) |
