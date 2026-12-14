# weapon:thebell 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thebell.shield`<br>叛逆的守护者 | on_health_events | 装备者本人受到伤害并实际扣血，45 秒一次（按本地文本只认装备者自己，gcsim 未判断受伤角色） | 生成仅保护装备者的无属性护盾（吸收量为装备者生命值上限的 20%/23%/26%/29%/32%，持续 10 秒或直到护盾失效） | [trigger_shield](../../src/gi_simulator/equipment/weapons/the_bell/mechanics.py) |
| `weapon:thebell.damage_bonus`<br>叛逆的守护者·护盾庇护 | party_buffs | 装备者处于护盾庇护下（装备者在场且有任意护盾，或装备者持有钟剑自身的护盾时后台也算） | 造成的伤害提升 12%/15%/18%/21%/24%（StatMod，随面板快照） | [party_shielded_buffs](../../src/gi_simulator/equipment/weapons/the_bell/mechanics.py) |
| `weapon:thebell.expiry`<br>护盾与限频结束 | on_event / expiry | 钟剑护盾到期或被击破（ShieldEndEvent），或 45 秒限频结束 | 清除护盾标记或恢复可触发状态 | [handle_shield_end](../../src/gi_simulator/equipment/weapons/the_bell/mechanics.py) |
