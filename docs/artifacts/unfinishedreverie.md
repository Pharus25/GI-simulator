# artifact:unfinishedreverie 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:unfinishedreverie.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力提高 18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:unfinishedreverie.bonus`<br>增伤 | collect | 至少装备4件 | 造成的伤害提升 10% × 层数（初始 5 层，按面板计算时读取，gcsim StatMod 同） | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/unfinishedreverie/mechanics.py) |
| `artifact:unfinishedreverie.stacks`<br>燃烧检查 | battle | 每 30 帧检查：敌人处于燃烧状态则记录；超过 360 帧未见燃烧则减 1 层，本次检查看到燃烧则加 1 层；每次变化后 60 帧内不再变化（gcsim 同） | 层数在 0～5 之间变化 | [battle_adapter](../../src/gi_simulator/equipment/artifacts/unfinishedreverie/battle.py) |
