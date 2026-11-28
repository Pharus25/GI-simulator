# character:lanyan 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:lanyan.skill`<br>凤缕随翦舞 | action | 点按施放凤缕随翦舞 | 突进并在接触敌人后向后腾跃（按帧战斗第七帧接触，腾跃六十六帧）；接触十一帧后唤出凤缕护盾（保护当前场上角色，吸收量基于蓝砚的攻击力，持续十二点五秒，对风元素伤害 250% 吸收）。单目标视为突进总能接触敌人；长按瞄准不支持 | [dash_contact](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.ring`<br>翦月环 | action / resolve_action | 因凤缕随翦舞腾跃至空中时点按普通攻击或元素战技（不消耗战技次数，也不推进普攻段数） | 抛出翦月环，在敌人间回旋，共造成三段风元素战技伤害（第三十八、六十二、八十五帧，独立附着冷却组）；本次战技第一次命中时产生三个风元素微粒 | [cast_ring](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.a1`<br>四戈封刀灵卜 | battle | 突破一，突进接触敌人时角色周围（敌人附着或角色自身）存在火、水、雷、冰元素（按此优先顺序） | 凤缕护盾转化为对应元素（对该元素伤害 250% 吸收）；这次战技的翦月环每段附加原本 50% 的对应元素伤害（元素战技伤害，独立的附着冷却组） | [absorb_element](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.a4`<br>苍翎镇邪敕符 | before_hit | 突破四，翦月环（含转化元素伤害）或鹍弦踏月出的伤害 | 伤害值分别提升蓝砚元素精通的 309% 与 774%；元素精通取抛出翦月环或施放爆发时的数值（gcsim 同，爆发不计同时获得的四命元素精通） | [apply_hit_modifiers](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.burst`<br>鹍弦踏月出 | action | 施放鹍弦踏月出 | 造成三段风元素范围伤害（2U，标准附着冷却）；牵引效果不模拟 | [build_effects](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.c1`<br>「若有人兮云之际」 | action | 一命且有突破一，这次凤缕随翦舞触发了元素转化 | 抛出翦月环时额外抛出一枚（同样三段，并附加转化元素伤害；按帧战斗第三十八、六十四、九十帧命中） | [cast_ring](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.c2`<br>「舞袂翩兮扬玉霓」 | battle | 二命，凤缕护盾存在期间，当前场上角色的普通攻击命中敌人；每两秒至多一次 | 凤缕护盾恢复百分之四十吸收量（按当前攻击力计算的完整吸收量），至多恢复至完整吸收量，元素与到期时间不变。只在按帧战斗中生效（显式接口不跟踪护盾） | [restore_shield](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.c4`<br>「揽龙鹰兮结血珠」 | action | 四命，施放鹍弦踏月出 | 施放时即生效（gcsim 同）：十二秒内队伍中所有角色元素精通提升六十点 | [build_effects](../../src/gi_simulator/skills/lanyan/mechanics.py) |
| `character:lanyan.c6`<br>「愿随风兮鸣银鸾」 | battle | 六命 | 凤缕随翦舞可使用两次（冷却依次恢复） | [battle_adapter](../../src/gi_simulator/skills/lanyan/battle.py) |
| `character:lanyan.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/lanyan/definition.py) |
