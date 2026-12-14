# weapon:theflute 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:theflute.harmonic`<br>和弦 | on_hit / battle | 装备者在前台，普通攻击或重击命中，0.5 秒至多获得 1 个和音；和音共用 30 秒并在每次获得时刷新 | 积攒 5 个和音后立即清空，1 帧后对周围敌人造成 100%/125%/150%/175%/200% 攻击力的物理伤害 | [gain_harmonic](../../src/gi_simulator/equipment/weapons/the_flute/mechanics.py) |
| `weapon:theflute.expiry`<br>效果结束 | expiry | 30 秒内未再次获得和音，或 0.5 秒限频结束 | 清空和音或恢复可触发 | [expire_in_place](../../src/gi_simulator/equipment/weapons/the_flute/mechanics.py) |
