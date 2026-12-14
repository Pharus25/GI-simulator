# weapon:lithicblade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:lithicblade.liyue_party`<br>千岩诀·同心 | party_buffs | 队伍中每有一位璃月角色（含装备者自身与兹白），至多 4 层 | 每层提升装备者 7%/8%/9%/10%/11% 攻击力与 3%/4%/5%/6%/7% 暴击率 | [party_liyue_buffs](../../src/gi_simulator/equipment/weapons/lithic/mechanics.py) |
