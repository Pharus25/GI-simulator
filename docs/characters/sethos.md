# character:sethos 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:sethos.shadowpiercing_shot`<br>贯影箭 | before_hit | 二段蓄力瞄准射击（charged_attack） | 攻击力倍率之外另加基于元素精通的基础伤害；寂想瞑影期间无法瞄准射击 | [before_hit](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.skill_energy`<br>古仪·鸣砂掣雷 · 恢复能量 | on_event | 战技命中触发感电、月感电、超导、星超导、超载、原激化、超激化或超绽放（雷元素攻击不会触发扩散） | 恢复 12 点元素能量，每次施放至多一次 | [on_event](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.dusk_bolt`<br>瞑弦矢 | before_hit | 寂想瞑影持续期间普通攻击出手 | 转为无法被附魔覆盖的雷元素重击伤害，并附加基于元素精通的基础伤害（按爆发等级）；退场解除 | [before_hit](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.a1`<br>黑鸢的密喻 | action | 突破等级 ≥ 1，瞄准射击 | 每点能量缩短 0.285 秒蓄力（至多计入 20 点）；出手时消耗计入的能量（一段蓄力消耗 50%） | [battle_adapter](../../src/gi_simulator/skills/sethos/battle.py) |
| `character:sethos.a4`<br>砂王的赐礼 | before_hit | 突破等级 ≥ 4，贯影箭出手时持有热砂炫影 | 基础伤害提升元素精通的 700%；首次命中 5 秒后或命中 4 枚后移除，首次命中 15 秒后重新获得 | [before_hit](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.c1`<br>封龛谒灵歌 | before_hit | 命之座 ≥ 1，贯影箭 | 暴击率 +15% | [before_hit](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.c2`<br>寂秘纸草经 | buffs | 命之座 ≥ 2，瞄准射击消耗能量、战技恢复能量、施放爆发 | 雷元素伤害加成 +15%，每种条件独立计时 10 秒，至多 2 层 | [collect_buffs](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.c4`<br>真念鸵羽集 | action | 命之座 ≥ 4 | 需要同时命中 2 名及以上敌人，单目标模型中不会触发，未实现 | [build_effects](../../src/gi_simulator/skills/sethos/mechanics.py) |
| `character:sethos.c6`<br>巡日塔门书 | after_hit | 命之座 ≥ 6 且突破等级 ≥ 1，贯影箭命中 | 返还突破一消耗的能量，每 15 秒至多一次 | [shadow_hit](../../src/gi_simulator/skills/sethos/mechanics.py) |
