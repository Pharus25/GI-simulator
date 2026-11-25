# weapon:absolution 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:absolution.crit_damage`<br>暴击伤害提升 | collect | 装备即生效 | 暴击伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/absolution/mechanics.py) |
| `weapon:absolution.stack`<br>死之契 | health | 装备者的生命之契数值增加（每次增加一层，无触发间隔） | 获得一层，持续 6 秒（各层共用并刷新），至多三层 | [gain_stack](../../src/gi_simulator/equipment/weapons/absolution/mechanics.py) |
| `weapon:absolution.damage`<br>死之契·增伤 | collect | 拥有层数 | 装备者造成的伤害每层按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/absolution/mechanics.py) |
| `weapon:absolution.expiry`<br>效果结束 | expiry | 6 秒持续时间结束 | 清除层数 | [expire_absolution](../../src/gi_simulator/equipment/weapons/absolution/mechanics.py) |
