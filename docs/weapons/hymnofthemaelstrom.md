# weapon:hymnofthemaelstrom 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:hymnofthemaelstrom.healing_bonus`<br>治疗加成提升 | collect | 装备即生效 | 装备者治疗加成按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/hymn_of_the_maelstrom/mechanics.py) |
| `weapon:hymnofthemaelstrom.vintage`<br>告真的蜜酿 | healing | 装备者进行治疗（前后台均可） | 获得一层，持续十秒（刷新），至多三层 | [gain_vintage](../../src/gi_simulator/equipment/weapons/hymn_of_the_maelstrom/mechanics.py) |
| `weapon:hymnofthemaelstrom.hp`<br>告真的蜜酿·生命值上限 | collect | 拥有告真的蜜酿 | 每层装备者生命值上限按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/hymn_of_the_maelstrom/mechanics.py) |
| `weapon:hymnofthemaelstrom.attack`<br>告真的蜜酿·攻击力 | party_buffs | 拥有告真的蜜酿 | 装备者生命值上限超过 40000 的部分每 1000 点使当前场上角色攻击力提升，每层有上限 | [party_attack_buffs](../../src/gi_simulator/equipment/weapons/hymn_of_the_maelstrom/mechanics.py) |
| `weapon:hymnofthemaelstrom.boost`<br>冻结或星扩散强化 | event | 队伍中角色触发冻结或星扩散 | 五秒内生命值上限与攻击力提升额外提高 75% | [boost](../../src/gi_simulator/equipment/weapons/hymn_of_the_maelstrom/mechanics.py) |
| `weapon:hymnofthemaelstrom.expiry`<br>效果结束 | expiry | 告真的蜜酿十秒或强化五秒结束 | 清除层数或强化 | [expire_hymn](../../src/gi_simulator/equipment/weapons/hymn_of_the_maelstrom/mechanics.py) |
