# weapon:xiphosmoonlight 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:xiphosmoonlight.er_conversion`<br>镇灵的低语 | initialize / periodic / collect / party_buffs | 战斗开场及每 10 秒触发一次（后台也生效）；显式接口调用 refresh_xiphos 刷新 | 按装备者当时的非 Extra 元素精通为自身提供元素充能效率，并为其他队员提供 30%（均标为 extra=True），持续 12 秒，刷新覆盖旧值，不同装备者可叠加 | [refresh_xiphos](../../src/gi_simulator/equipment/weapons/xiphos_moonlight/mechanics.py) |
| `weapon:xiphosmoonlight.expiry`<br>效果结束 | expiry | 12 秒持续时间结束 | 清除自身与队伍的元素充能效率加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/xiphos_moonlight/mechanics.py) |
