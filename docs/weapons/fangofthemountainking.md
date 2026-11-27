# weapon:fangofthemountainking 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:fangofthemountainking.skill_stack`<br>悬木祝赐·元素战技 | on_hit | 装备者在场时自己的元素战技命中敌人，每 0.5 秒至多一次 | 获得 1 层悬木祝赐（每层 6 秒，独立计时） | [skill_stack](../../src/gi_simulator/equipment/weapons/fangofthemountainking/mechanics.py) |
| `weapon:fangofthemountainking.reaction_stack`<br>悬木祝赐·燃烧 / 烈绽放 | event | 队伍中任意角色（含后台）触发燃烧（仅燃烧开始时，gcsim OnBurning 同）或烈绽放，每 2 秒至多一次 | 获得 3 层悬木祝赐；已满 6 层时替换最早获得的层 | [reaction_stack](../../src/gi_simulator/equipment/weapons/fangofthemountainking/mechanics.py) |
| `weapon:fangofthemountainking.bonus`<br>悬木祝赐 | hit_buffs | 持有悬木祝赐，装备者的元素战技或元素爆发伤害命中 | 每层按精炼提升伤害（命中时读取层数，gcsim 同） | [stack_bonus](../../src/gi_simulator/equipment/weapons/fangofthemountainking/mechanics.py) |
