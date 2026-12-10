# character:barbara 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:barbara.skill_droplet`<br>演唱，开始♪·水珠伤害 | action | 施放元素战技「演唱，开始♪」 | 召唤 2 颗跃动水珠对周围敌人造成水元素伤害，并开启「歌声之环」 | [cast_skill](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.melody_tick`<br>歌声之环·旋律附着 | battle | 「歌声之环」持续期间，按帧战斗中首次第 3 帧、之后每 1.5 秒（90 帧） | 对周围敌人造成一次 0 伤害的 1U 水元素命中（与水珠共用战技附着冷却） | [build_effects](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.self_tick`<br>歌声之环·持续治疗与潮湿 | battle | 「歌声之环」持续期间，首次第 3 帧、之后每 5 秒（300 帧） | 按施放时面板为当前场上角色恢复生命值，并对当前场上角色施加 0.3 秒（18 帧）水元素自身附着 | [sample_cast](../../src/gi_simulator/skills/barbara/battle.py) |
| `character:barbara.hit_heal`<br>歌声之环·普重命中治疗 | after_hit | 「歌声之环」持续期间，芭芭拉的普通攻击或重击命中敌人 | 为全队恢复生命值；重击命中时恢复量为普通攻击的 4 倍 | [on_hit_effects](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.burst_heal`<br>闪耀奇迹♪ | action | 施放元素爆发「闪耀奇迹♪」 | 基于芭芭拉的生命值上限为全队恢复大量生命值 | [cast_burst](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.a1`<br>光辉的季节 | note | 突破一，角色处于「歌声之环」中 | 体力消耗降低 12%（当前引擎不模拟体力消耗，仅注释说明） | [cast_skill](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.a4`<br>安可 | battle | 突破四，「歌声之环」持续期间，当前场上角色获得元素微粒或元素晶球 | 延长「歌声之环」持续时间 1 秒（60 帧），单次战技期间至多延长 5 次 | [on_particles](../../src/gi_simulator/skills/barbara/battle.py) |
| `character:barbara.c1`<br>彩色歌谣 | battle | 解锁一命 | 每 10 秒（600 帧）为芭芭拉恢复 1 点元素能量 | [initialize](../../src/gi_simulator/skills/barbara/battle.py) |
| `character:barbara.c2`<br>元气迸发 | buffs | 解锁二命 | 「演唱，开始♪」冷却时间降低 15%；战技持续期间当前场上自己的角色获得 15% 水元素伤害加成 | [collect_buffs](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.c4`<br>努力即魔法 | after_hit | 解锁四命，「歌声之环」持续期间（gcsim 口径），芭芭拉重击命中敌人 | 每命中一个敌人恢复 1 点元素能量，单次重击至多恢复 5 点 | [on_hit_effects](../../src/gi_simulator/skills/barbara/mechanics.py) |
| `character:barbara.c6`<br>将一切美好献给你 | note | 解锁六命，芭芭拉处于后台且队友倒下 | 立即复苏该角色并恢复至 100% 生命值，每 15 分钟一次（当前引擎不模拟角色倒下与复活，仅注释说明） | [build_effects](../../src/gi_simulator/skills/barbara/mechanics.py) |
