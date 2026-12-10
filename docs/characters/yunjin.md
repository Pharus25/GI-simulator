# character:yunjin 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yunjin.skill_shield`<br>旋云开相护盾 | action | 施放旋云开相（点按或蓄力） | 按云堇生命值上限生成岩元素护盾，持续至本次战技命中释放完毕（gcsim 点按亦生成持续至命中帧的护盾） | [cast_skill](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.a1`<br>务守本真 | action | 被攻击瞬间施放旋云开相（受击判定不模拟，可通过动作参数 perfect=1 显式触发） | 以点按动作帧施放长按二段蓄力伤害与产球 | [parse_skill_params](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.flag_grant`<br>飞云旗阵施加 | action | 施放元素爆发破嶂见旌仪（第 35 帧生效） | 为全队各自赋予 30 次飞云旗阵，持续 12 秒，并记录本次爆发等级 | [cast_burst](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.flag_bonus`<br>飞云旗阵增伤 | before_hit | 持有飞云旗阵次数的角色以普通攻击命中敌人 | 按云堇当前防御力乘以飞云旗阵倍率（含突破四加成）追加基础伤害，并消耗该角色 1 次生效次数 | [apply_flag](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.flag_expire`<br>飞云旗阵到期 | expiry | 飞云旗阵持续时间结束 | 清除全队剩余的飞云旗阵次数 | [expire_yunjin](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.a4`<br>莫从恒蹊 | before_hit | 突破四，队伍中存在 1/2/3/4 种元素类型 | 飞云旗阵追加伤害额外提高云堇当前防御力的 2.5%/5%/7.5%/11.5% | [a4_bonus_ratio](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.c1`<br>飞身趟马 | battle | 一命，按帧战斗中计算旋云开相冷却 | 旋云开相冷却时间减少 18%（540 帧缩短为 443 帧） | [party_cooldown_reduction](../../src/gi_simulator/skills/yunjin/battle.py) |
| `character:yunjin.c2`<br>诸般切末 | action | 二命，施放破嶂见旌仪（第 35 帧生效） | 全队普通攻击伤害提高 15%，持续 12 秒（不随飞云旗阵次数耗尽而提前消失） | [cast_burst](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.c4`<br>昇堂吊云 | on_event | 四命，云堇触发结晶或月结晶反应 | 云堇自身防御力提高 20%，持续 12 秒，重复触发刷新 | [on_event](../../src/gi_simulator/skills/yunjin/mechanics.py) |
| `character:yunjin.c6`<br>庄谐并举 | battle | 六命，角色处于飞云旗阵状态且仍有剩余次数 | 普通攻击攻击速度提高 12% | [party_attack_speed](../../src/gi_simulator/skills/yunjin/battle.py) |
| `character:yunjin.talent_levels`<br>命座天赋加级 | talent_bonus | 输入为基础等级；达到三命或五命 | 元素爆发在 3 命提高 3 级，元素战技在 5 命提高 3 级；至多 15 级 | [talent_level](../../src/gi_simulator/skills/yunjin/definition.py) |
