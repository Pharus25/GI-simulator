# weapon:blacktassel 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:blacktassel.damage_bonus`<br>克柔 | hit | 对史莱姆类敌人造成伤害（显式输入 slime_enemy=True，不限伤害类型与前后台；按帧战斗单目标模型无敌人种类且 gcsim 为 NoEffect，不触发） | 造成的伤害提升 40%/50%/60%/70%/80% | [hit_damage_bonus](../../src/gi_simulator/equipment/weapons/black_tassel/mechanics.py) |
