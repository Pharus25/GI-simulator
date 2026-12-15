# weapon:earthshaker 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:earthshaker.skill_damage`<br>苍翠之路的誓言 | on_event / collect | 队伍中任一角色（含后台）触发超载、蒸发、融化、火扩散、火结晶、燃烧（仅点燃时）或烈绽放（本地文本写「火元素相关反应」，按 gcsim 实现不含绽放与超绽放） | 装备者元素战技造成的伤害提升 16%/20%/24%/28%/32%，持续 8 秒，重复触发刷新持续时间 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/earthshaker/mechanics.py) |
| `weapon:earthshaker.expiry`<br>增益到期 | expiry | 8 秒持续时间结束 | 元素战技伤害加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/earthshaker/mechanics.py) |
