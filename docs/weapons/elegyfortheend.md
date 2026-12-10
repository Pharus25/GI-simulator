# weapon:elegyfortheend 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:elegyfortheend.mastery`<br>元素精通提高 | collect | 装备即生效 | 装备者的元素精通按精炼提高 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/elegy_for_the_end/mechanics.py) |
| `weapon:elegyfortheend.sigil`<br>追思之符 | hit | 元素战技或元素爆发命中敌人（前后台均可），每 0.2 秒至多一次，不在二十秒冷却中 | 获得一枚追思之符 | [gain_sigil](../../src/gi_simulator/equipment/weapons/elegy_for_the_end/mechanics.py) |
| `weapon:elegyfortheend.song`<br>千年的大乐章·别离之歌 | hit | 拥有四枚追思之符 | 消耗全部符，全队十二秒元素精通与攻击力提升（同类千年大乐章效果不叠加），二十秒内不再获得符 | [gain_sigil](../../src/gi_simulator/equipment/weapons/elegy_for_the_end/mechanics.py) |
| `weapon:elegyfortheend.expiry`<br>限频与冷却结束 | expiry | 追思之符限频或二十秒冷却结束 | 恢复可获得追思之符 | [expire_elegy](../../src/gi_simulator/equipment/weapons/elegy_for_the_end/mechanics.py) |
