# weapon:lumidouceelegy 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:lumidouceelegy.attack`<br>攻击力提升 | collect | 常驻 | 按精炼提高装备者攻击力 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/lumidouceelegy/mechanics.py) |
| `weapon:lumidouceelegy.burning_stack`<br>触发燃烧 | event | 装备者触发燃烧（仅燃烧开始时，gcsim OnBurning 同；后台也可触发） | 获得 1 层（至多 2 层），8 秒持续时间刷新；无触发间隔 | [burning_stack](../../src/gi_simulator/equipment/weapons/lumidouceelegy/mechanics.py) |
| `weapon:lumidouceelegy.dendro_stack`<br>对燃烧敌人造成草元素伤害 | on_hit | 装备者的草元素伤害命中后敌人处于燃烧状态（后台也可触发） | 获得 1 层（至多 2 层），8 秒持续时间刷新；无触发间隔 | [dendro_stack](../../src/gi_simulator/equipment/weapons/lumidouceelegy/mechanics.py) |
| `weapon:lumidouceelegy.bonus`<br>增伤 | hit_buffs | 持有层数 | 每层按精炼提高造成的伤害（命中时读取，gcsim 同；获得层数的这次命中本身不享受） | [stack_bonus](../../src/gi_simulator/equipment/weapons/lumidouceelegy/mechanics.py) |
| `weapon:lumidouceelegy.energy`<br>恢复元素能量 | event / on_hit | 获得层数后为 2 层（叠至 2 层或刷新 2 层），每 12 秒至多一次 | 恢复按精炼的元素能量 | [gain_stack](../../src/gi_simulator/equipment/weapons/lumidouceelegy/mechanics.py) |
