# character:mitya 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:mitya.stellar_enable`<br>星耀祝礼·极密协议 | reaction_capabilities | 米提亚在队伍中 | 队伍的超导反应转为星超导；触发后在 3 秒内（突破一过载炉心时 6 秒内）每 1.5 秒创造 1 枚递变信标并变换极星辉域，刷新持续时间 | [reaction_capabilities](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.stellar_base`<br>星超导基础伤害提升 | prepare_reaction_damage | 队伍角色造成星超导伤害（含直接星超导） | 基于米提亚元素精通，每点提升 0.028% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.core`<br>律定·变量侦测 | action / battle adapter | 点按创造稳态炉心，长按创造过载炉心；施放后 6 秒内再点按可切换状态（1.5 秒一次） | 稳态炉心周期造成雷伤并在信标溢出或炉心结束时消耗信标造成直接星超导伤害；过载炉心允许不耗体力的递变聚爆 | [build_effects](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.implosion`<br>递变聚爆 | action | 存在过载炉心且至少拥有 1 枚递变信标时施放重击 | 不消耗体力，造成雷元素范围伤害并持续消耗递变信标，每枚造成一次直接星超导伤害 | [build_effects](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.burst`<br>解析·递变之理 | action / before_hit | 施放元素爆发 | 造成攻击力与元素精通混合倍率雷伤，并创造 3 枚递变信标 | [build_effects](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.a1`<br>基准承压测验 | buffs / on_event | 突破一，存在侦测炉心 | 稳态时每枚信标使全队元素精通 +30；过载时星超导后改为 6 秒内每 1.5 秒获得 1 枚信标 | [collect_buffs](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.a4`<br>超限易爆试剂 | action / buffs | 突破二，创造递变信标 | 递变信标持续时间提升至 10 秒；创造后 15 秒内米提亚暴击率 +5%，至多 4 层 | [grant_beacons](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.c1`<br>缺位寻踪的观察者 | action / buffs | 一命 | 信标上限提升至 5 枚；施放战技额外创造 1 枚；炉心期间场上角色暴伤 +40%；创造信标回 10 能量（8 秒一次） | [grant_beacons](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.c2`<br>惰性之外的沉寂物 | buffs | 二命，侦测炉心存在期间 | 极星辉域内敌人冰雷抗性 -20%；稳态全队精通 +123；过载场上角色精通 +234 | [collect_buffs](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.c4`<br>衰变相生的同位素 | action / on_event | 四命，场上存在侦测炉心且累计消耗 5 枚递变信标 | 炉心造成米提亚元素精通 300% 的直接星超导伤害 | [consume_beacons](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.c6`<br>元素阶跃的理之门 | before_hit / action / prepare_reaction_damage | 六命 | 稳态炉心造成原本 115% 伤害；过载消耗信标时 34% 概率新建 1 枚；全队星超导伤害擢升 20% | [prepare_reaction_damage](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.expire`<br>米提亚状态到期 | expiry | 信标、炉心、切换窗口、切换冷却、突破二暴击率或一命回能冷却结束 | 清除或重置对应状态，稳态炉心结束时引爆剩余信标 | [expire_mitya](../../src/gi_simulator/skills/mitya/mechanics.py) |
| `character:mitya.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成 | 战技在 3 命提升三级；普攻在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/mitya/definition.py) |
