# character:fischl 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:fischl.oz`<br>奥兹 | action / periodic | 施放夜巡影翼或至夜幻现 | 召唤奥兹，存在期间每 59 帧发射雷之魔弹（召唤时锁定面板）；再次召唤奥兹则替换 | [build_effects](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.recast`<br>奥兹·再次召唤 | battle | 奥兹存在期间再次点按（skill_recast） | 重新锁定奥兹面板并重置攻击计时 | [build_effects](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.burst`<br>至夜幻现 | action | 施放元素爆发 | 雷元素伤害；结束时召唤奥兹（已在场则重置存在时间） | [build_effects](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.a4`<br>断罪雷影 | on_event | 突破四，奥兹在场时当前场上角色触发雷元素相关反应（每名角色 0.5 秒一次） | 降下圣裁之雷，造成菲谢尔 80% 攻击力的雷元素伤害（使用奥兹的面板） | [a4_triggered](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.c1`<br>幽邃鸦眼 | action | 一命，奥兹不在场时菲谢尔普通攻击 | 追加 22% 攻击力的物理伤害 | [build_effects](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.c2`<br>圣裁影羽 | before_hit | 二命，施放夜巡影翼 | 召唤伤害额外提高 200% 攻击力 | [apply_hit_modifiers](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.c4`<br>皇女幻绮谭 | action | 四命，施放至夜幻现 | 额外造成 222% 攻击力的雷元素伤害；效果结束时恢复 20% 生命值 | [build_effects](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.c6`<br>永夜之禽 | battle | 六命，奥兹在场时当前场上角色开始普通攻击（持续普攻时每 60 帧一次） | 奥兹存在时间延长 2 秒；协同攻击造成 30% 攻击力的雷元素伤害 | [oz_frames](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.expire`<br>奥兹离场 | expiry | 奥兹存在时间结束 | 奥兹不在场 | [expire_fischl](../../src/gi_simulator/skills/fischl/mechanics.py) |
| `character:fischl.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/fischl/definition.py) |
