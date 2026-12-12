# character:thoma 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:thoma.skill_shield`<br>烈烧佑命护盾 | action / battle | 施放元素战技「烈烧佑命之侍护」或触发「炽火崩破」时 | 按托马生命值上限唤出火元素护盾（对火伤 250% 吸收），剩余吸收量叠加并刷新 8 秒持续时间，不超过上限 | [grant_shield](../../src/gi_simulator/skills/thoma/mechanics.py) |
| `character:thoma.burst`<br>炽火大铠 | action / battle | 施放元素爆发「真红炽火之大铠」后处于炽火大铠期间（15 秒，二命 18 秒） | 当前场上角色普通攻击命中/起手时每 1 秒至多触发一次「炽火崩破」火元素范围伤害并唤出护盾 | [prepare_inputs](../../src/gi_simulator/skills/thoma/battle.py) |
| `character:thoma.a1`<br>甲衣交叠 | buffs / battle | 突破一：当前场上自己的角色获取或刷新烈烧佑命护盾（0.3 秒冷却，切人重置） | 护盾强效提升 5%，持续 6 秒，至多叠加 5 层（25%） | [collect_buffs](../../src/gi_simulator/skills/thoma/mechanics.py) |
| `character:thoma.a4`<br>烈火攻燔 | before_hit | 突破四：炽火崩破造成伤害时 | 炽火崩破伤害提高，提高值相当于托马生命值上限的 2.2% | [apply_hit_modifiers](../../src/gi_simulator/skills/thoma/mechanics.py) |
| `character:thoma.c1`<br>同袍的义理 | shield_damaged | 一命：处于托马烈烧佑命护盾庇护下的其他角色受到攻击时（20 秒冷却） | 烈烧佑命之侍护与真红炽火之大铠冷却时间各减少 3 秒 | [shield_damaged](../../src/gi_simulator/skills/thoma/battle.py) |
| `character:thoma.c2`<br>僚佐的才巧 | action | 二命：施放真红炽火之大铠时 | 炽火大铠持续时间延长 3 秒 | [burst_duration](../../src/gi_simulator/skills/thoma/mechanics.py) |
| `character:thoma.c4`<br>用臣的久计 | action | 四命：施放真红炽火之大铠后 | 为托马恢复 15 点元素能量 | [build_effects](../../src/gi_simulator/skills/thoma/mechanics.py) |
| `character:thoma.c6`<br>炽烧的至心 | action / battle | 六命：获取或刷新烈烧佑命护盾时 | 队伍中所有角色的普通攻击、重击与下落攻击伤害提升 15%，持续 6 秒 | [grant_shield](../../src/gi_simulator/skills/thoma/mechanics.py) |
