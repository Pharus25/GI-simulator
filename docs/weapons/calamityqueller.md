# weapon:calamityqueller 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:calamityqueller.elemental_bonus`<br>所有元素伤害加成 | collect | 装备即生效 | 按精炼获得所有元素伤害加成（不含物理） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/calamity_queller/mechanics.py) |
| `weapon:calamityqueller.consummation`<br>圆顿 | cast | 装备者施放元素战技（追击动作除外） | 获得或刷新二十秒圆顿，已有层数保留 | [activate_consummation](../../src/gi_simulator/equipment/weapons/calamity_queller/mechanics.py) |
| `weapon:calamityqueller.stacks`<br>圆顿叠层 | battle / explicit | 圆顿存在期间每经过一秒（显式接口由调用方推进） | 攻击力提升叠加一层，至多六层 | [advance_calamity](../../src/gi_simulator/equipment/weapons/calamity_queller/mechanics.py) |
| `weapon:calamityqueller.attack`<br>圆顿攻击力 | collect | 圆顿存在 | 攻击力按层数提升；装备者处于后台时翻倍 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/calamity_queller/mechanics.py) |
| `weapon:calamityqueller.expiry`<br>圆顿结束 | expiry | 持续时间结束 | 移除圆顿与全部层数 | [expire_calamity](../../src/gi_simulator/equipment/weapons/calamity_queller/mechanics.py) |
