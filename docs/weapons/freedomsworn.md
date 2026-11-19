# weapon:freedomsworn 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:freedomsworn.damage`<br>造成的伤害提高 | collect | 装备即生效 | 装备者造成的伤害按精炼提高 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/freedom_sworn/mechanics.py) |
| `weapon:freedomsworn.sigil`<br>奋起之符 | event | 装备者触发元素反应（前后台均可），每 0.5 秒至多一次，不在二十秒冷却中 | 获得一枚奋起之符 | [gain_sigil](../../src/gi_simulator/equipment/weapons/freedom_sworn/mechanics.py) |
| `weapon:freedomsworn.song`<br>千年的大乐章·抗争之歌 | event | 拥有两枚奋起之符 | 消耗全部符，全队十二秒普攻重击下落增伤与攻击力提升（同类千年大乐章效果不叠加），二十秒内不再获得符 | [gain_sigil](../../src/gi_simulator/equipment/weapons/freedom_sworn/mechanics.py) |
| `weapon:freedomsworn.expiry`<br>限频与冷却结束 | expiry | 奋起之符限频或二十秒冷却结束 | 恢复可获得奋起之符 | [expire_freedom](../../src/gi_simulator/equipment/weapons/freedom_sworn/mechanics.py) |
