# weapon:vividnotions 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:vividnotions.atk`<br>落虹之愿·攻击力 | collect | 装备即生效 | 按精炼提升装备者攻击力百分比 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/vivid_notions/mechanics.py) |
| `weapon:vividnotions.plunge_cd`<br>初霞之彩 / 苍暮之辉 | collect | 对应状态激活期间，作用于装备者的下落攻击（命中时实时读取） | 按精炼提升下落攻击暴击伤害 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/vivid_notions/mechanics.py) |
| `weapon:vividnotions.cast`<br>落虹之愿·施放触发 | on_cast | 进行下落攻击时开启「初霞之彩」；施放元素战技或元素爆发时开启「苍暮之辉」 | 各自持续 15 秒 | [trigger_on_cast](../../src/gi_simulator/equipment/weapons/vivid_notions/mechanics.py) |
| `weapon:vividnotions.hit`<br>落虹之愿·坠地冲击解除 | on_hit | 装备者下落攻击坠地冲击命中敌人（非下坠期间碰撞） | 命中 0.1 秒后解除未被刷新的「初霞之彩」与「苍暮之辉」 | [schedule_clear_on_hit](../../src/gi_simulator/equipment/weapons/vivid_notions/mechanics.py) |
| `weapon:vividnotions.expiry`<br>落虹之愿·到期 | expiry | 15 秒持续时间结束或命中 0.1 秒后解除 | 移除对应状态 | [expire_vivid_notions](../../src/gi_simulator/equipment/weapons/vivid_notions/mechanics.py) |
