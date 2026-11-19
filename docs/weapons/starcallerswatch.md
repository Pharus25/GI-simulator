# weapon:starcallerswatch 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:starcallerswatch.mastery`<br>元素精通 | collect | 装备即生效 | 按精炼提高装备者元素精通 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/starcallers_watch/mechanics.py) |
| `weapon:starcallerswatch.mirror`<br>照夜之镜 | event | 装备者创造护盾（护盾事件）且十四秒限频就绪 | 获得十五秒照夜之镜，并开始十四秒限频 | [activate_mirror](../../src/gi_simulator/equipment/weapons/starcallers_watch/mechanics.py) |
| `weapon:starcallerswatch.mirror_bonus`<br>照夜之镜增伤 | collect | 照夜之镜存在，对象为队伍中的当前场上角色 | 造成的伤害按精炼提升 | [party_mirror_buffs](../../src/gi_simulator/equipment/weapons/starcallers_watch/mechanics.py) |
| `weapon:starcallerswatch.expiry`<br>照夜之镜结束与限频恢复 | expiry | 照夜之镜或限频时间结束 | 移除效果或恢复可触发状态 | [expire_starcaller](../../src/gi_simulator/equipment/weapons/starcallers_watch/mechanics.py) |
