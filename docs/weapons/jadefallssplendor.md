# weapon:jadefallssplendor 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:jadefallssplendor.burst`<br>定土玉圭·爆发触发 | cast | 装备者施放元素爆发 | 产生或刷新持续 3 秒的「定土玉圭」效果 | [activate_on_burst](../../src/gi_simulator/equipment/weapons/jadefalls_splendor/mechanics.py) |
| `weapon:jadefallssplendor.shield`<br>定土玉圭·护盾触发 | event | 装备者创造护盾（前台或后台均可） | 产生或刷新持续 3 秒的「定土玉圭」效果 | [activate_on_shield](../../src/gi_simulator/equipment/weapons/jadefalls_splendor/mechanics.py) |
| `weapon:jadefallssplendor.elemental_damage`<br>定土玉圭·元素伤害加成 | buffs | 「定土玉圭」效果期间 | 基于装备者生命值上限，每 1000 点使对应元素类型伤害加成提高 0.3%～1.1%，至多 12%～44% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/jadefalls_splendor/mechanics.py) |
| `weapon:jadefallssplendor.energy`<br>定土玉圭·能量恢复 | battle | 「定土玉圭」持续期间（按 gcsim 为激活/刷新后 142 帧，未再次刷新覆盖） | 为装备者恢复按精炼提升的元素能量（4.5～6.5 点） | [state_event](../../src/gi_simulator/equipment/weapons/jadefalls_splendor/battle.py) |
| `weapon:jadefallssplendor.expiry`<br>定土玉圭结束 | expiry | 3 秒持续时间结束 | 清除「定土玉圭」状态 | [expire_jadefalls_splendor](../../src/gi_simulator/equipment/weapons/jadefalls_splendor/mechanics.py) |
