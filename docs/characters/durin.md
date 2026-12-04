# character:durin 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:durin.skill_window`<br>精质转变 | build_effects | 施放元素战技且未处于精质转变窗口 | 开启 6 秒精质转变窗口，期间再次施放战技触发白化之是，普攻触发黑度之否 | [build_effects](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.skill_recast`<br>转变·白化之是 / 黑度之否 | build_effects | 精质转变窗口内施放战技或普攻 | 切换至白化之是或黑度之否状态（30 秒），每 6 秒至多恢复一次元素能量 | [build_effects](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.burst`<br>白化法·如光流变 / 黑度法·如星阴燃 | build_effects | 施放元素爆发 | 依据当前形态造成三段初始火伤并召唤白焰之龙（20 跳）或黑蚀之龙（16 跳）周期攻击 | [build_effects](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.a1_white`<br>光灵遵神数显现·白焰减抗 | on_event | 突破一、白焰之龙期间触发燃烧/超载/火扩散/火结晶，或对燃烧敌人造成火/草伤害 | 降低敌人火元素及对应反应元素抗性 20%（魔导·秘仪下 35%），持续 6 秒 | [handle_reaction_event](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.a1_black`<br>光灵遵神数显现·黑蚀反应增伤 | collect_buffs | 突破一、黑蚀之龙期间 | 杜林触发蒸发与融化伤害提升 40%（魔导·秘仪下 70%） | [collect_buffs](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.a4`<br>混沌如黑夜构成 | before_hit | 突破四、白焰之龙或黑蚀之龙间歇攻击命中时消耗 1 层肇象（初始 10 层） | 每 100 攻击力使本次原本伤害提升 3%，至多 75% | [apply_a4_bonus](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.c1_white`<br>红土之逆·白化 | before_hit | 一命、白焰之龙期间其他场上角色普攻/重击/下落/战技/爆发命中 | 消耗 1 层轮变启迪（每人 20 层），附加杜林攻击力 60% 的基础伤害 | [apply_c1_bonus](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.c1_black`<br>红土之逆·黑度 | before_hit | 一命、黑蚀之龙期间杜林元素爆发命中 | 消耗 2 层轮变启迪（20 层），附加杜林攻击力 150% 的基础伤害 | [apply_c1_bonus](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.c2`<br>无底之想 | on_event | 二命、施放爆发后 20 秒内触发火相关反应或对燃烧敌人造成火/草伤害 | 全队火元素与对应反应元素伤害提升 50%，持续 6 秒 | [handle_reaction_event](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.c4`<br>流溢之原 | collect_buffs | 四命 | 杜林元素爆发伤害提升 40%；消耗轮变启迪时有 30% 几率不消耗层数 | [collect_buffs](../../src/gi_simulator/skills/durin/mechanics.py) |
| `character:durin.c6`<br>双重诞生 | collect_buffs | 六命 | 爆发伤害无视 30% 防御；白化命中降防 30%（6 秒）；黑度额外无视 40% 防御 | [collect_buffs](../../src/gi_simulator/skills/durin/mechanics.py) |
