# weapon:breezebornerefrain 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:breezebornerefrain.er`<br>蝰蛇的谣歌·充能 | collect | 装备即生效 | 元素充能效率提升 | [collect_er_buff](../../src/gi_simulator/equipment/weapons/breezeborne_refrain/mechanics.py) |
| `weapon:breezebornerefrain.hymn`<br>纯净者的圣咏 | party_hit | 装备者的元素战技或元素爆发命中敌人前（不要求在场，不含反应伤害），「蛇信的死毒」未生效且每 2 帧（0.03 秒）至多 1 层 | 获得 1 层「纯净者的圣咏」，叠至 3 层时清零并进入 12 秒「蛇信的死毒」 | [on_skill_or_burst_hit](../../src/gi_simulator/equipment/weapons/breezeborne_refrain/mechanics.py) |
| `weapon:breezebornerefrain.viper`<br>蛇信的死毒 | party_buffs | 「蛇信的死毒」持续 12 秒（720 帧）期间；多名装备者不叠加，取最高精炼 | 全队造成的星烁反应伤害提升 | [party_stellar_buffs](../../src/gi_simulator/equipment/weapons/breezeborne_refrain/mechanics.py) |
| `weapon:breezebornerefrain.expiry`<br>状态到期 | expiry | 2 帧叠层间隔或 12 秒「蛇信的死毒」结束（到期帧仍生效，下一帧失效） | 恢复叠层资格或结束「蛇信的死毒」 | [expire_breezeborne_refrain](../../src/gi_simulator/equipment/weapons/breezeborne_refrain/mechanics.py) |
