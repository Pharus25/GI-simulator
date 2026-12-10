# weapon:urakumisugiri 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:urakumisugiri.passive`<br>锦之花与龛中剑 | buffs | 常驻 | 普通攻击与元素战技伤害按精炼提升，处于强化期间提升 100%；装备者防御力提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/uraku_misugiri/mechanics.py) |
| `weapon:urakumisugiri.boost`<br>锦之花与龛中剑·强化 | on_party_damage | 当前场上角色造成岩元素伤害（gcsim 不限场上角色） | 十五秒内普通攻击与元素战技增伤提升 100%（刷新） | [observe_geo_damage](../../src/gi_simulator/equipment/weapons/uraku_misugiri/mechanics.py) |
| `weapon:urakumisugiri.expiry`<br>强化结束 | expiry | 十五秒结束 | 增伤恢复为基础值 | [expire_uraku_misugiri](../../src/gi_simulator/equipment/weapons/uraku_misugiri/mechanics.py) |
