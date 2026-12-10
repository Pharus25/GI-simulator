# weapon:kagurasverity 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:kagurasverity.stack`<br>神乐舞 | cast | 装备者在场施放元素战技（含角色注册的其他战技施放动作） | 获得一层，持续 24 秒（各层共用并刷新），至多三层 | [gain_stack](../../src/gi_simulator/equipment/weapons/kaguras_verity/mechanics.py) |
| `weapon:kagurasverity.skill`<br>神乐舞·战技增伤 | collect | 拥有层数 | 装备者的元素战技伤害每层按精炼提升；三层时另获得所有元素伤害加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/kaguras_verity/mechanics.py) |
| `weapon:kagurasverity.stellar`<br>神乐舞·星超导增伤 | prepare_reaction_damage | 拥有层数 | 装备者造成的星超导反应伤害每层按精炼提升 | [stellar_modifiers](../../src/gi_simulator/equipment/weapons/kaguras_verity/mechanics.py) |
| `weapon:kagurasverity.expiry`<br>效果结束 | expiry | 24 秒持续时间结束 | 清除层数 | [expire_kagura](../../src/gi_simulator/equipment/weapons/kaguras_verity/mechanics.py) |
