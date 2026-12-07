# artifact:adaycarvedfromrisingwinds 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:adaycarvedfromrisingwinds.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力 +18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:adaycarvedfromrisingwinds.window`<br>命中触发 | hit | 至少装备4件，装备者的普通攻击、重击、元素战技或元素爆发命中敌人（不要求在场） | 开启或刷新 6 秒效果（命中后生效，gcsim 同） | [open_window](../../src/gi_simulator/equipment/artifacts/adaycarvedfromrisingwinds/mechanics.py) |
| `artifact:adaycarvedfromrisingwinds.bonus`<br>风与牧歌的眷怜 / 决意 | collect | 效果持续期间 | 攻击力 +25%；魔女会成员暴击率再 +20% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/adaycarvedfromrisingwinds/mechanics.py) |
