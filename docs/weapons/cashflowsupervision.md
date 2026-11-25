# weapon:cashflowsupervision 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:cashflowsupervision.attack`<br>攻击力提升 | collect | 装备即生效 | 攻击力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/cashflow_supervision/mechanics.py) |
| `weapon:cashflowsupervision.stack`<br>黄金的血潮 | health | 装备者为场上角色时当前生命值提升（有效治疗）或降低（任意来源），每 0.3 秒至多一次 | 获得一层，持续 4 秒（各层共用并刷新），至多三层 | [gain_stack](../../src/gi_simulator/equipment/weapons/cashflow_supervision/mechanics.py) |
| `weapon:cashflowsupervision.bonus`<br>黄金的血潮·增伤 | collect | 拥有层数 | 每层提高普通攻击伤害与重击伤害 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/cashflow_supervision/mechanics.py) |
| `weapon:cashflowsupervision.stellar`<br>黄金的血潮·星超导增伤 | prepare_reaction_damage | 拥有层数 | 装备者造成的星超导反应伤害每层按精炼提升 | [stellar_modifiers](../../src/gi_simulator/equipment/weapons/cashflow_supervision/mechanics.py) |
| `weapon:cashflowsupervision.attack_speed`<br>黄金的血潮·攻击速度 | battle | 三层时，在上一段普通攻击动画中开始下一段普通攻击（gcsim） | 攻击速度按精炼提升（缩短普攻的衔接帧，不改变命中帧） | [attack_speed](../../src/gi_simulator/equipment/weapons/cashflow_supervision/battle.py) |
| `weapon:cashflowsupervision.expiry`<br>效果结束 | expiry | 4 秒持续时间或 0.3 秒触发间隔结束 | 清除层数或恢复可触发 | [expire_cashflow](../../src/gi_simulator/equipment/weapons/cashflow_supervision/mechanics.py) |
