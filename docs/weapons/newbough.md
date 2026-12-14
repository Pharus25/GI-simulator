# weapon:newbough 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:newbough.cast`<br>叶脉蔓生·战技窗口 | cast | 装备者在场施放元素战技 | 开启或刷新 12 秒元素战技窗口 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/newbough/mechanics.py) |
| `weapon:newbough.verdant`<br>蓊郁 | hit / party_buffs | 元素战技窗口内，装备者的攻击命中敌人（含后台、反应伤害与直接星烁伤害，同 gcsim OnEnemyHit；每 1 秒至多触发一次） | 获得 1 层「蓊郁」（至多 3 层，共用 6 秒并刷新）；常态每层提升攻击力与元素精通，处于「辉映·星烁」时改为更高攻击力且无元素精通 | [on_enemy_hit](../../src/gi_simulator/equipment/weapons/newbough/mechanics.py) |
| `weapon:newbough.stellar`<br>蓊郁·星烁增伤 | party_buffs | 装备者处于「辉映·星烁」且持有「蓊郁」层数 | 每层提升装备者造成的星烁反应伤害（星超导、星扩散及直接星烁伤害） | [collect_buffs](../../src/gi_simulator/equipment/weapons/newbough/mechanics.py) |
| `weapon:newbough.expiry`<br>效果结束 | expiry | 12 秒战技窗口、6 秒「蓊郁」持续时间或 1 秒触发间隔结束 | 关闭战技窗口、清空「蓊郁」层数或恢复可触发 | [expire_newbough](../../src/gi_simulator/equipment/weapons/newbough/mechanics.py) |
