# weapon:fleuvecendreferryman 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:fleuvecendreferryman.skill_crit`<br>元素战技暴击率 | hit | 装备者的元素战技伤害 | 暴击率按精炼提升 | [skill_crit](../../src/gi_simulator/equipment/weapons/fleuve_cendre_ferryman/mechanics.py) |
| `weapon:fleuvecendreferryman.recharge`<br>施放战技后充能 | cast | 装备者在场施放元素战技 | 五秒内元素充能效率按精炼提升 | [activate_recharge](../../src/gi_simulator/equipment/weapons/fleuve_cendre_ferryman/mechanics.py) |
| `weapon:fleuvecendreferryman.expiry`<br>充能结束 | expiry | 五秒结束 | 清除元素充能效率提升 | [expire_fleuve_cendre](../../src/gi_simulator/equipment/weapons/fleuve_cendre_ferryman/mechanics.py) |
