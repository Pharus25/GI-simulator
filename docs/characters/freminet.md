# character:freminet 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:freminet.skill.pers_time`<br>浮冰增压 · 佩伊刻计 | action | 未处于佩伊刻计状态时施放元素战技 | 造成冰元素上挑攻击伤害，进入持续 10 秒的佩伊刻计状态（0 阶压力）；4 阶时普攻替换为高压粉碎并重置普攻段数；到期时清零压力阶级 | [build_effects](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.skill.frost`<br>浮冰增压 · 霜寒 | action | 处于佩伊刻计状态时进行普通攻击（0～3 阶） | 立即提升 1 阶压力阶级（潜猎模式下额外提升 1 阶），并在普攻命中后释放视为元素战技伤害的冰元素霜寒（与战技共用附着冷却） | [build_effects](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.skill.shattering_pressure`<br>浮冰增压 · 高压粉碎 | action | 处于佩伊刻计状态时再次施放元素战技，或 4 阶时进行普通攻击 | 依 0～4 阶压力阶级造成冰元素及/或物理战技伤害，并移除佩伊刻计状态 | [build_effects](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.skill.spiritbreath_thorn`<br>浮冰增压 · 灵息之刺 | action | 上挑攻击后，距上次灵息之刺已达 9 秒间隔 | 第 62 帧快照并命中，造成 0 元素量的芒性冰元素战技伤害 | [battle_adapter](../../src/gi_simulator/skills/freminet/battle.py) |
| `character:freminet.skill.particles`<br>浮冰增压 · 元素微粒 | battle | 上挑攻击命中或四阶高压粉碎命中，各自有 0.3 秒限频 | 各自产生 2 个冰元素微粒；潜猎模式中改为各产生 1 个 | [battle_adapter](../../src/gi_simulator/skills/freminet/battle.py) |
| `character:freminet.burst.stalking`<br>猎影潜袭 · 潜猎模式 | action | 施放元素爆发 | 重置元素战技冷却，进入持续 10 秒的潜猎模式（退场即解除）：战技冷却缩短 70%，普攻额外提升 1 阶，霜寒伤害为原本的 200% | [build_effects](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.a1.cooldown_reduction`<br>饱和深潜 | action | 突破等级 ≥ 1 且施放不足四阶的高压粉碎 | 浮冰增压的冷却时间缩短 1 秒 | [battle_adapter](../../src/gi_simulator/skills/freminet/battle.py) |
| `character:freminet.a4.shatter_bonus`<br>并流式冷凝机关 | before_hit | 突破等级 ≥ 4 且菲米尼触发碎冰反应后的 5 秒内 | 高压粉碎（冰元素与物理段）造成的伤害提高 40% | [before_hit](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.c1.pressure_crit_rate`<br>深水与泡沫之梦 | before_hit | 命之座 ≥ 1 层 | 高压粉碎的暴击率提高 15% | [before_hit](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.c2.energy`<br>企鹅与丰渥之国 | action | 命之座 ≥ 2 层且施放高压粉碎 | 恢复 2 点元素能量；四阶高压粉碎改为恢复 3 点 | [build_effects](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.c4.reaction_atk`<br>雪月与芦笛之舞 | buffs | 命之座 ≥ 4 层，菲米尼触发冰冻、碎冰、超导或星超导反应后 6 秒内（与六命共用 0.3 秒限频） | 攻击力提升 9%，至多叠加 2 层 | [collect_buffs](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.c6.reaction_crit_damage`<br>梦晓与决意之刻 | buffs | 命之座 ≥ 6 层，菲米尼触发冰冻、碎冰、超导或星超导反应后 6 秒内（与四命共用 0.3 秒限频） | 暴击伤害提升 12%，至多叠加 3 层 | [collect_buffs](../../src/gi_simulator/skills/freminet/mechanics.py) |
| `character:freminet.a3.aquatic_stamina`<br>深水引航 | static | 水中探索 | 水中耐力消耗降低 35%（非战斗探索效果，不模拟） | [build_effects](../../src/gi_simulator/skills/freminet/mechanics.py) |
