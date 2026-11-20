# weapon:thewidsith 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thewidsith.debut`<br>登场主题曲 | switch | 装备者切人登场且不在三十秒冷却中（按帧战斗用战斗随机数等概率选择；显式接口由调用方指定） | 十秒内获得宣叙调（攻击力）、咏叹调（全元素伤害）或间奏曲（元素精通）之一 | [debut](../../src/gi_simulator/equipment/weapons/the_widsith/mechanics.py) |
| `weapon:thewidsith.theme`<br>主题曲效果 | collect | 主题曲生效中 | 按主题曲与精炼提供属性 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/the_widsith/mechanics.py) |
| `weapon:thewidsith.expiry`<br>主题曲与冷却结束 | expiry | 十秒或三十秒结束 | 清除主题曲或恢复可触发 | [expire_widsith](../../src/gi_simulator/equipment/weapons/the_widsith/mechanics.py) |
