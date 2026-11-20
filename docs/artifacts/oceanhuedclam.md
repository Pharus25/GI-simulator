# artifact:oceanhuedclam 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:oceanhuedclam.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 治疗加成提高15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:oceanhuedclam.record`<br>海染泡沫·记录 | after_healing | 至少装备4件，装备者进行治疗（含后台） | 记录回复量（含溢出，至多三万）；不在泡沫冷却中时产生持续三秒的海染泡沫，三点五秒内不再产生 | [record_healing](../../src/gi_simulator/equipment/artifacts/ocean_hued_clam/mechanics.py) |
| `artifact:oceanhuedclam.burst`<br>海染泡沫·爆炸 | expiry | 海染泡沫持续时间结束 | 造成百分之九十记录量的物理伤害（只受抗性影响，不计防御、增伤与暴击），并清空记录 | [pop_bubble](../../src/gi_simulator/equipment/artifacts/ocean_hued_clam/mechanics.py) |
