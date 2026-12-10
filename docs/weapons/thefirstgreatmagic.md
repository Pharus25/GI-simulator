# weapon:thefirstgreatmagic 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thefirstgreatmagic.charged`<br>伟大者帕西法尔·重击增伤 | buffs | 常驻 | 重击造成的伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/the_first_great_magic/mechanics.py) |
| `weapon:thefirstgreatmagic.gimmick`<br>手法 / 演技 | party_buffs | 队伍中同元素角色（含自身，至多 3）计「手法」，异元素角色（至多 3）计「演技」 | 「手法」1/2/3 层按精炼提升攻击力；「演技」移动速度加成当前不模拟 | [party_gimmick_buffs](../../src/gi_simulator/equipment/weapons/the_first_great_magic/mechanics.py) |
