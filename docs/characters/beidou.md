# character:beidou 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:beidou.normal_attack`<br>征涛·普通攻击、重击与下落 | action | 施放普通攻击（五段）、重击或下落攻击 | 造成对应物理伤害（钝击，标准附着冷却）；重击与下落攻击在 gcsim 中未实现，按帧战斗使用暂定帧 | [build_effects](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.skill`<br>捉浪 | action | 施放元素战技「捉浪」（支持参数 counter=0/1/2，skill 默认 0、skill_hold 默认 2） | 生成仅保护北斗自身、持续至第 23 帧挥砍命中的雷元素护盾（对雷元素 250% 吸收）；第 23 帧造成 2U 雷元素钝击无附着冷却伤害（基础倍率 + counter × 受击提升倍率），命中产出 2 + counter 颗雷元素微粒（0.4 秒冷却） | [cast_skill](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.burst`<br>斫雷 | action | 施放元素爆发「斫雷」 | 第 28 帧造成 4U 雷元素无附着冷却初段伤害（命中时读取面板）；开启持续 15 秒的「雷兽之盾」，降低当前场上角色受到的伤害，并在施放第 0 帧锁定面板供后续闪雷使用 | [cast_burst](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.lightning`<br>斫雷·闪雷 | battle | 「雷兽之盾」持续期间，当前场上角色的普通攻击或重击命中敌人（每 1 秒至多触发 1 次） | 1 帧后释放 1 道 1U 雷元素标准附着冷却的闪雷（沿用施放「斫雷」第 0 帧锁定的面板） | [battle_adapter](../../src/gi_simulator/skills/beidou/battle.py) |
| `character:beidou.burst_reduction`<br>斫雷·伤害减免 | finalize_action | 「雷兽之盾」持续期间，当前场上角色动作带有敌方受击伤害 | 按爆发等级降低受到的伤害（先于护盾吸收结算）；抗打断能力不模拟 | [finalize_action](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.a1`<br>遍宇灵光 | action | 突破一，在被攻击瞬间施放「捉浪」反击（通过 counter=2 或 skill_hold 表达） | 「捉浪」直接获得最高伤害加成（2 次受击提升） | [cast_skill](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.a4`<br>霹雳连霄 | buffs | 突破四，施放拥有最高伤害加成（counter=2）的「捉浪」后的 10 秒内 | 北斗的普通攻击与重击伤害提高 15%，普通攻击速度提高 15%（按 gcsim 为常驻攻速加成）；重击准备时间缩短因重击为暂定帧而未模拟 | [collect_buffs](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.a3`<br>拥涛踏潮 | note | 固有天赋，队伍角色游泳时 | 游泳消耗的体力降低 20%（当前引擎不模拟体力消耗） | [build_effects](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.c1`<br>鱼龙沉四方 | action | 解锁一命，施放「斫雷」时 | 生成吸收量等同于北斗生命值上限 16%、持续 15 秒的雷元素护盾（保护当前场上角色，对雷元素 250% 吸收；在闪雷锁面板之后生成） | [cast_burst](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.c2`<br>赫赫雷涌起 | note | 解锁二命，「斫雷」的闪雷命中敌人 | 闪雷可额外弹跳 2 个敌人；单目标战斗中无其他可弹跳目标，不产生额外命中（与 gcsim 单目标一致） | [battle_adapter](../../src/gi_simulator/skills/beidou/battle.py) |
| `character:beidou.c4`<br>牵星觅乡岸 | after_hit | 解锁四命，北斗在场受到攻击后的 10 秒内，普通攻击命中敌人 | 1 帧后额外造成 20% 攻击力的雷元素伤害（无攻击类型，触发当帧锁面板，1U 雷元素并与闪雷共用附着冷却组） | [after_hit](../../src/gi_simulator/skills/beidou/mechanics.py) |
| `character:beidou.c6`<br>北斗祓幽孽 | battle | 解锁六命，「斫雷」持续期间 | 周围敌人的雷元素抗性降低 15%（按帧战斗按 gcsim 自第 30 帧起每 30 帧刷新 1.5 秒至第 900 帧，初段第 28 帧不享受；显式接口直接施加 15 秒减抗） | [battle_adapter](../../src/gi_simulator/skills/beidou/battle.py) |
