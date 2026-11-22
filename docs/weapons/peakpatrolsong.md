# weapon:peakpatrolsong 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:peakpatrolsong.stacks`<br>荣花之歌 | on_hit / buffs | 装备者普通攻击或下落攻击命中（0.1 秒一次） | 每层防御力与所有元素伤害加成提升，6 秒，至多 2 层 | [gain_stack](../../src/gi_simulator/equipment/weapons/peak_patrol_song/mechanics.py) |
| `weapon:peakpatrolsong.team`<br>荣花之歌·队伍 | on_hit | 叠至 2 层或 2 层时刷新 | 按装备者防御力每 1000 点提高全队所有元素伤害加成（有上限），15 秒 | [gain_stack](../../src/gi_simulator/equipment/weapons/peak_patrol_song/mechanics.py) |
