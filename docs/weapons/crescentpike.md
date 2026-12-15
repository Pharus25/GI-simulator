# weapon:crescentpike 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:crescentpike.window`<br>注能之针 | on_particles | 队伍拾取元素微粒或元素晶球时，装备者处于场上 | 获得持续 5 秒的注能状态，重复拾取刷新持续时间 | [on_particles](../../src/gi_simulator/equipment/weapons/crescent_pike/battle.py) |
| `weapon:crescentpike.proc`<br>注能之针 | hit | 注能状态期间，装备者的普通攻击或重击命中敌人且造成大于 0 的伤害 | 入队时锁定面板，1 帧后追加一次攻击力 20%/25%/30%/35%/40% 的物理伤害（武器技标签，无 ICD，无限频） | [trigger_proc](../../src/gi_simulator/equipment/weapons/crescent_pike/mechanics.py) |
