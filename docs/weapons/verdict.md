# weapon:verdict 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:verdict.attack`<br>攻击力提升 | collect | 常驻 | 按精炼提高装备者攻击力 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/verdict/mechanics.py) |
| `weapon:verdict.seal`<br>约印 | event | 队伍角色拾取结晶晶片（结晶护盾事件），或队伍触发月结晶（每 1 秒至多一次） | 获得一枚约印（至多 2 枚）；所有约印的 15 秒持续时间一起刷新 | [gain_seal](../../src/gi_simulator/equipment/weapons/verdict/mechanics.py) |
| `weapon:verdict.skill_bonus`<br>约印·元素战技增伤 | hit_buffs | 持有约印，装备者的元素战技伤害命中 | 每枚约印按精炼提升本次伤害（命中时读取，gcsim 同） | [seal_bonus](../../src/gi_simulator/equipment/weapons/verdict/mechanics.py) |
| `weapon:verdict.clear`<br>约印移除 | on_hit / expiry | 持有约印时装备者的元素战技首次造成伤害（此后 0.2 秒内的元素战技伤害仍享受增伤），或约印持续时间结束 | 0.2 秒后移除所有约印 | [open_clear_window](../../src/gi_simulator/equipment/weapons/verdict/mechanics.py) |
