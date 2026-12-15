# weapon:forestregalia 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:forestregalia.leaf`<br>森林王器·种识之叶 | on_event / expiry | 装备者触发燃烧、原激化、超激化、蔓激化、绽放、月绽放、超绽放或烈绽放（后台也可触发，20 秒限频） | 产生种识之叶；按帧战斗延迟 60 帧由当前场上角色拾取（显式接口立即由当前场上角色拾取），元素精通提升 12 秒，效果不叠加 | [on_reaction](../../src/gi_simulator/equipment/weapons/leaf_of_consciousness/mechanics.py) |
| `weapon:forestregalia.icd`<br>限频结束 | expiry | 20 秒限频结束 | 恢复产生种识之叶的资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/leaf_of_consciousness/mechanics.py) |
