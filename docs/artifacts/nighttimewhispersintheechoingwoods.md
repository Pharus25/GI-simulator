# artifact:nighttimewhispersintheechoingwoods 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:nighttimewhispersintheechoingwoods.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力提高 18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:nighttimewhispersintheechoingwoods.window`<br>施放元素战技 | on_cast | 装备者在场施放元素战技 | 开启 10 秒岩元素伤害加成窗口（刷新） | [open_window](../../src/gi_simulator/equipment/artifacts/nighttimewhispersintheechoingwoods/mechanics.py) |
| `artifact:nighttimewhispersintheechoingwoods.geo_bonus`<br>岩元素伤害加成 | collect | 窗口内 | 岩元素伤害加成 +20%，强化时 +50%（按面板计算时读取，gcsim StatMod 同） | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/nighttimewhispersintheechoingwoods/mechanics.py) |
| `artifact:nighttimewhispersintheechoingwoods.enhanced`<br>结晶护盾 / 月笼强化 | event / battle | 装备者在场时处于结晶护盾庇护下（拾取晶片、带着结晶护盾切入），或窗口内每 2 秒检查到附近存在月笼 | 效果提高 150%；护盾结束、装备者退场或月笼消失后保留 1 秒（gcsim lastF 判定） | [battle_adapter](../../src/gi_simulator/equipment/artifacts/nighttimewhispersintheechoingwoods/battle.py) |
