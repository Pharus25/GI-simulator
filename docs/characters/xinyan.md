# character:xinyan 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:xinyan.skill_shield`<br>热情拂扫 | action / battle adapter | 施放热情拂扫，按命中敌人数决定护盾等级（默认单目标 hits=1；1破前 0/1/2/3+ 名对应 1/1/2/3 级） | 第 28 帧形成持续 12 秒的火元素护盾（对火元素伤害有 250% 吸收效果）；挥舞命中产 4 颗火元素微粒（0.2 秒 ICD） | [build_effects](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.skill_dot`<br>热情拂扫 · 三级护盾持续伤害 | periodic / battle adapter | 热情拂扫形成三级护盾·舞遍节拍且护盾仍存在 | 每 2 秒对周围敌人造成一次无 ICD 的弱火元素战技伤害 | [build_effects](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.burst_dot`<br>叛逆刮弦 · 火元素持续伤害 | periodic / battle adapter | 施放叛逆刮弦后 | 第 57 帧起每 17 帧造成一次火元素爆发伤害，共 7 次（共用默认 2.5s/3hit 附着冷却） | [build_effects](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.a1`<br>「没听众也要演奏…」 | action / battle adapter | 突破等级 >= 1 | 热情拂扫二级护盾所需命中敌人数降为 1 名、三级护盾降为 2 名（单目标默认 hits=1 时形成二级护盾） | [resolve_shield_level](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.a4`<br>「…这才是摇滚！」 | buffs | 突破等级 >= 4 且当前场上角色处于热情拂扫护盾保护下 | 造成的物理伤害提高 15%（按命中时实时读取） | [collect_buffs](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.a_passive`<br>摇滚的食谱 | none | 未模拟 | 完美烹饪防御类食物的 2 倍产出概率属于生活天赋，不参与战斗模拟 | [build_effects](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.c1`<br>绝命的加速 | after_hit / battle adapter | 命座 >= 1，辛焱在前台造成暴击（每 5 秒至多触发一次） | 5 秒内普通攻击与重击的攻击速度提升 12%（引擎攻速仅缩放普通攻击状态内的后续普攻，重击暂不缩放） | [after_hit](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.c2`<br>开场即兴段 | before_hit / battle adapter | 命座 >= 2，施放叛逆刮弦时 | 叛逆刮弦物理伤害暴击率提升 100%，第 43 帧形成三级护盾并在第 65、83 帧额外触发 2 次三级护盾火伤脉冲 | [before_hit](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.c3`<br>摭分的指法 | definition | 命座 >= 3 | 热情拂扫技能等级提高 3 级 | [build_effects](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.c4`<br>节奏的传染 | after_hit | 命座 >= 4，热情拂扫挥舞伤害命中敌人 | 敌人物理抗性降低 15%，持续 12 秒 | [after_hit](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.c5`<br>返场的高呼 | definition | 命座 >= 5 | 叛逆刮弦技能等级提高 3 级 | [build_effects](../../src/gi_simulator/skills/xinyan/mechanics.py) |
| `character:xinyan.c6`<br>地狱里摇摆 | before_hit | 命座 >= 6，辛焱进行重击时 | 基于当前防御力的 50% 获得固定攻击力加成（重击体力消耗降低 30% 不模拟） | [before_hit](../../src/gi_simulator/skills/xinyan/mechanics.py) |
