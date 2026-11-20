# artifact:songofdayspast 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:songofdayspast.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 治疗加成提高15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:songofdayspast.yearning`<br>渴盼 | healing | 至少装备4件，装备者进行治疗（前后台均可） | 开始或延续六秒的渴盼，记录治疗量（含溢出，至多 15000；多名装备者共用一个） | [record_healing](../../src/gi_simulator/equipment/artifacts/song_of_days_past/mechanics.py) |
| `artifact:songofdayspast.waves`<br>彼时的浪潮 | party_hit | 渴盼结束后十秒内，当前场上角色的普攻、重击、下落、战技或爆发命中 | 附加记录量 8% 的基础伤害，至多 5 次 | [wave_hit](../../src/gi_simulator/equipment/artifacts/song_of_days_past/mechanics.py) |
| `artifact:songofdayspast.expiry`<br>效果转变与结束 | expiry | 渴盼六秒或彼时的浪潮十秒结束 | 渴盼转为彼时的浪潮；彼时的浪潮移除 | [expire_song](../../src/gi_simulator/equipment/artifacts/song_of_days_past/mechanics.py) |
