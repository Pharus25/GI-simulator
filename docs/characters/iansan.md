# character:iansan 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:iansan.skill`<br>电掣雷驰与疾速雷霆飞缒 | action | 施放元素战技电掣雷驰 | 造成具有夜魂性质的雷元素伤害，获得54点夜魂值并进入16秒夜魂加持（每秒消耗6点，降到0.2以下退出）；5秒内点按普攻或在夜魂加持期间重击转为不耗体力的「雷霆飞缒」。 | [build_effects](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.burst`<br>力的三原理（动能标示） | action / buffs | 施放元素爆发力的三原理且动能标示存在（12秒，6命延长3秒） | 造成具有夜魂性质的雷元素范围伤害并获得15点夜魂值；每0.3秒按伊安珊非额外攻击力与夜魂值刷新增益，使当前场上角色获得至多上限的攻击力提升（extra=True）；每秒为伊安珊恢复夜魂值。 | [collect_buffs](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.a1`<br>突破一：强化抗阻练习 | after_hit / on_event / buffs | 解锁突破一且「雷霆飞缒」命中敌人（或2命施放元素爆发） | 获得15秒「标准动作」（夜魂加持结束时消失）：伊安珊攻击力提升20%，每秒动能标示额外恢复1点夜魂值；当前场上角色产生或消耗夜魂值时，下一次恢复提升至4点（2.8秒一次）。 | [on_event](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.a4`<br>突破二：动能梯度测验 | on_event / periodic | 解锁突破四且队伍触发夜魂迸发后10秒内，伊安珊恢复至少1点夜魂值 | 为当前场上角色恢复相当于伊安珊攻击力60%的生命值（2.8秒一次）。 | [a4_heal_effects](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.c1`<br>一命：万事从来开头难 | nightsoul_consume | 解锁一命且处于夜魂加持状态，累计消耗6点夜魂值 | 为伊安珊恢复15点元素能量，每18秒至多触发一次。 | [consume_nightsoul](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.c2`<br>二命：偷懒是健身大忌! | action / buffs | 解锁二命且解锁突破一，「标准动作」持续期间且伊安珊处于后台 | 施放元素爆发时立即获得「标准动作」；伊安珊处于后台时，使队伍中当前场上角色攻击力提升30%。 | [collect_buffs](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.c3`<br>三命：科学的饮食规划 | talent_upgrade | 解锁三命 | 元素战技「电掣雷驰」的技能等级提高3级。 | [cast_skill](../../src/gi_simulator/skills/iansan/actions.py) |
| `character:iansan.c4`<br>四命：循序渐进是关键 | prepare_action / periodic | 解锁四命且动能标示存在期间，其他当前场上角色施放元素爆发 | 获得2层「原力激扬」（每次动能标示至多触发一次），恢复夜魂值时消耗1层额外恢复4点；恢复溢出时，下一次恢复额外获得本次溢出量50%的夜魂值。 | [prepare_action](../../src/gi_simulator/skills/iansan/mechanics.py) |
| `character:iansan.c5`<br>五命：还没有到极限呢！ | talent_upgrade | 解锁五命 | 元素爆发「力的三原理」的技能等级提高3级。 | [cast_burst](../../src/gi_simulator/skills/iansan/actions.py) |
| `character:iansan.c6`<br>六命：「沃陆之邦」的训教 | buffs | 解锁六命且夜魂值恢复量溢出 | 动能标示持续时间延长3秒；夜魂值恢复溢出时获得3秒「极限发力」，使当前场上角色造成的伤害提升25%。 | [collect_buffs](../../src/gi_simulator/skills/iansan/mechanics.py) |
