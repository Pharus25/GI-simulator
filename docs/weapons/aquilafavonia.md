# weapon:aquilafavonia 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:aquilafavonia.attack`<br>西风之鹰的抗争 | buffs | 常驻 | 攻击力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/aquila_favonia/mechanics.py) |
| `weapon:aquilafavonia.trigger`<br>西风之鹰的抗争·苏醒 | health | 装备者受到伤害（动作带 incoming_damage，扣除护盾后仍扣血），不在 15 秒冷却中 | 进入 15 秒冷却；按帧战斗中立即按装备者攻击力治疗当前场上角色，1 帧后造成攻击力比例的物理伤害（gcsim 同） | [observe_damage_taken](../../src/gi_simulator/equipment/weapons/aquila_favonia/mechanics.py) |
| `weapon:aquilafavonia.effects`<br>西风之鹰的抗争·治疗与伤害 | battle | 按帧战斗中触发苏醒 | 治疗与伤害按触发时锁定的装备者面板结算 | [state_event](../../src/gi_simulator/equipment/weapons/aquila_favonia/battle.py) |
| `weapon:aquilafavonia.expiry`<br>冷却结束 | expiry | 15 秒结束 | 可再次触发 | [expire_aquila](../../src/gi_simulator/equipment/weapons/aquila_favonia/mechanics.py) |
