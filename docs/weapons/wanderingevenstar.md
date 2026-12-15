# weapon:wanderingevenstar 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:wanderingevenstar.atk_buff`<br>林野晚星 | initialize / periodic / collect / party_buffs | 战斗开始第 0 帧及此后每 10 秒（后台也会触发） | 按刷新当时装备者非 Extra 元素精通的 24%～48% 为装备者提供 Extra 固定攻击力，其余队员获得该数值 30% 的 Extra 固定攻击力，持续 12 秒并在下次刷新时替换；多件同名武器可叠加 | [refresh_wandering_evenstar](../../src/gi_simulator/equipment/weapons/wandering_evenstar/mechanics.py) |
| `weapon:wanderingevenstar.expiry`<br>增益到期 | expiry | 12 秒（720 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除装备者与队友的 Extra 固定攻击力加成 | [expire_wandering_evenstar](../../src/gi_simulator/equipment/weapons/wandering_evenstar/mechanics.py) |
