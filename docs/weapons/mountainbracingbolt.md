# weapon:mountainbracingbolt 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:mountainbracingbolt.skill_bonus`<br>越峰之望 | collect | 常驻 | 元素战技造成的伤害提升 12%/15%/18%/21%/24% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/mountain_bracing_bolt/mechanics.py) |
| `weapon:mountainbracingbolt.other_skill`<br>越峰之望 | on_party_cast | 队伍中其他角色施放元素战技（施放时装备者处于后台，后续动作不触发） | 装备者的元素战技造成的伤害再提升 12%/15%/18%/21%/24%，持续 8 秒，重复触发刷新 | [on_other_skill_cast](../../src/gi_simulator/equipment/weapons/mountain_bracing_bolt/mechanics.py) |
| `weapon:mountainbracingbolt.expiry`<br>效果到期 | expiry | 8 秒持续时间结束 | 清除其他角色施放战技提供的额外元素战技伤害加成 | [expire_mountain_bracing_bolt](../../src/gi_simulator/equipment/weapons/mountain_bracing_bolt/mechanics.py) |
