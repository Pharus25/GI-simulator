# character:candace 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:candace.shield`<br>圣仪·苍鹭庇卫 · 护盾 | action | 长按战技 | 举盾期间获得只保护坎蒂丝的水元素护盾，到挥出攻击为止（gcsim 点按也给护盾，本地描述只有长按） | [shield_event](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.a1`<br>流羽交护 | action | 突破等级 ≥ 1，长按写作 skill_hold[perfect=1]（长按期间受到攻击） | 立即完成蓄力，攻击提前 55 帧打出 | [adjust_timing](../../src/gi_simulator/skills/candace/battle.py) |
| `character:candace.cast_hp`<br>出手时的生命值上限 | before_hit | 战技、爆发、水波冲击与衍潮冲击命中 | 基础伤害按出手时的生命值上限计算（gcsim 同） | [apply_cast_hp](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.crown_infusion`<br>赤冕祝祷 · 水元素附魔 | before_hit | 赤冕祝祷期间，当前场上的单手剑、双手剑、长柄武器角色 | 普攻、重击、下落攻击转为水元素伤害，每 30 帧与登场时刷新 60 帧 | [before_hit](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.crown_bonus`<br>赤冕祝祷 · 伤害加成 | before_hit | 赤冕祝祷期间，角色的普通攻击造成元素伤害 | 伤害提高 20% | [before_hit](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.a4`<br>漫沙陨穹 | before_hit | 突破等级 ≥ 4，赤冕祝祷期间，角色的普通攻击造成元素伤害 | 坎蒂丝每 1000 点生命值上限使伤害提高 0.5%（命中时的生命值上限） | [before_hit](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.wave`<br>圣仪·灰鸰衒潮 · 水波冲击 | party_switch | 赤冕祝祷期间角色登场，每次爆发至多 3 次 | 登场后 1 帧造成基于坎蒂丝生命值上限的水元素伤害 | [battle_adapter](../../src/gi_simulator/skills/candace/battle.py) |
| `character:candace.c1`<br>赤沙的归嗣 | action | 命之座 ≥ 1 | 赤冕祝祷延长 3 秒 | [crown_duration](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.c2`<br>贯月的耀锋 | after_hit | 命之座 ≥ 2，战技命中敌人 | 坎蒂丝生命值上限 +20%，持续 15 秒 | [after_hit](../../src/gi_simulator/skills/candace/mechanics.py) |
| `character:candace.c4`<br>守戍的誓命 | action | 命之座 ≥ 4 | 长按战技的冷却时间与点按相同 | [adjust_timing](../../src/gi_simulator/skills/candace/battle.py) |
| `character:candace.c6`<br>衍溢的汐潮 | observe_hit | 命之座 ≥ 6，赤冕祝祷期间，坎蒂丝以外的当前场上角色用普通攻击造成元素伤害 | 1 帧后造成坎蒂丝生命值上限 15% 的水元素伤害（元素爆发伤害），每 2.3 秒至多一次 | [battle_adapter](../../src/gi_simulator/skills/candace/battle.py) |
