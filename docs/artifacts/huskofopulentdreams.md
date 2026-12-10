# artifact:huskofopulentdreams 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:huskofopulentdreams.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 防御力 +30% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:huskofopulentdreams.bonus`<br>问答层数 | collect | 至少装备4件，层数大于 0 | 每层防御力 +6%、岩元素伤害加成 +6% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/huskofopulentdreams/mechanics.py) |
| `artifact:huskofopulentdreams.on_field_stack`<br>在场岩元素命中叠层 | hit | 至少装备4件，装备者在场时自己的岩元素攻击命中敌人，0.3 秒一次 | 获得一层（满层时仍算作获得，重置 6 秒损失计时） | [gain_on_field](../../src/gi_simulator/equipment/artifacts/huskofopulentdreams/mechanics.py) |
| `artifact:huskofopulentdreams.off_field_stack`<br>后台叠层 | battle | 至少装备4件，装备者退场后（或开场就在后台）每 3 秒仍在后台 | 获得一层；再次登场后停止，下次退场重新计时（gcsim 同） | [battle_adapter](../../src/gi_simulator/equipment/artifacts/huskofopulentdreams/battle.py) |
| `artifact:huskofopulentdreams.decay`<br>层数损失 | expiry | 上次获得问答后 6 秒内未再获得 | 损失一层，之后每 6 秒再损失一层，直到再次获得或层数归零 | [expire_in_place](../../src/gi_simulator/equipment/artifacts/huskofopulentdreams/mechanics.py) |
