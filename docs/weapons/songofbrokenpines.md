# weapon:songofbrokenpines 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:songofbrokenpines.attack`<br>攻击力提高 | collect | 装备即生效 | 装备者的攻击力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/song_of_broken_pines/mechanics.py) |
| `weapon:songofbrokenpines.sigil`<br>低语之符 | hit | 装备者在场时普通攻击或重击命中敌人，每 0.3 秒至多一次，不在二十秒冷却中 | 获得一枚低语之符 | [gain_sigil](../../src/gi_simulator/equipment/weapons/song_of_broken_pines/mechanics.py) |
| `weapon:songofbrokenpines.song`<br>千年的大乐章·揭旗之歌 | hit | 拥有四枚低语之符 | 消耗全部符，全队十二秒普通攻击速度与攻击力提升（同类千年大乐章攻击力效果不叠加），二十秒内不再获得符 | [gain_sigil](../../src/gi_simulator/equipment/weapons/song_of_broken_pines/mechanics.py) |
| `weapon:songofbrokenpines.attack_speed`<br>千年的大乐章·揭旗之歌·攻速 | battle | 按帧战斗中，揭旗之歌持续期间当前场上角色在上一段普通攻击动画内开始下一段普通攻击（gcsim 的普通攻击状态，首段不加速） | 缩短普通攻击的衔接帧 | [party_attack_speed](../../src/gi_simulator/equipment/weapons/song_of_broken_pines/battle.py) |
| `weapon:songofbrokenpines.expiry`<br>限频、持续时间与冷却结束 | expiry | 低语之符限频、十二秒揭旗之歌或二十秒冷却结束 | 恢复可获得低语之符或结束攻速增益 | [expire_pines](../../src/gi_simulator/equipment/weapons/song_of_broken_pines/mechanics.py) |
