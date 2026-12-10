# weapon:harangeppakufutsu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:harangeppakufutsu.elemental`<br>白刃流转 | buffs | 常驻 | 所有元素伤害加成按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/haran_geppaku_futsu/mechanics.py) |
| `weapon:harangeppakufutsu.wavespike`<br>波穗 | cast | 装备者不在场时队伍中的角色施放元素战技（每 0.3 秒至多一次） | 获得一层波穗，至多两层 | [observe_cast](../../src/gi_simulator/equipment/weapons/haran_geppaku_futsu/mechanics.py) |
| `weapon:harangeppakufutsu.ripping`<br>波乱 | cast | 装备者在场施放元素战技且有波穗 | 消耗全部波穗，八秒内普通攻击伤害每层按精炼提升 | [observe_cast](../../src/gi_simulator/equipment/weapons/haran_geppaku_futsu/mechanics.py) |
| `weapon:harangeppakufutsu.expiry`<br>效果结束 | expiry | 波乱八秒或波穗间隔结束 | 清除波乱或恢复可获得波穗 | [expire_haran](../../src/gi_simulator/equipment/weapons/haran_geppaku_futsu/mechanics.py) |
