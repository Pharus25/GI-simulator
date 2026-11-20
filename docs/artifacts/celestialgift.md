# artifact:celestialgift 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:celestialgift.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素充能效率提高20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:celestialgift.guidance`<br>天光之引 | cast | 至少装备4件，装备者为魔女会成员并施放元素战技 | 二十秒内全队获得装备者元素类型的伤害加成；同名套装同元素不叠加 | [grant_guidance](../../src/gi_simulator/equipment/artifacts/celestial_gift/mechanics.py) |
| `artifact:celestialgift.hymn`<br>凡世颂歌 | party_buffs | 天光之引期间队伍有魔导·秘仪 | 加成提升至 40%，并按当前场上角色的元素类型为全队另加 40%（与装备者元素相同时不重复） | [active_element_buffs](../../src/gi_simulator/equipment/artifacts/celestial_gift/mechanics.py) |
| `artifact:celestialgift.expiry`<br>效果结束 | expiry | 二十秒结束 | 清除按当前场上角色元素的加成 | [expire_celestial_gift](../../src/gi_simulator/equipment/artifacts/celestial_gift/mechanics.py) |
