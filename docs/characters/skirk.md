# character:skirk 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:skirk.death_crossing`<br>死河渡断 | before_hit | 突破四，水冰队友命中记录生效且攻击属于指定普攻或爆发 | 按来源人数提升攻击天赋倍率 | [apply_death_crossing_bonus](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.wither_consume`<br>凋尽强化普攻 | before_hit | 七相一闪普通攻击，有凋尽次数并通过零点一秒间隔确认 | 消耗凋尽次数并按吸收裂隙数增伤 | [consume_wither_charge](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.rift_create`<br>虚境裂隙生成 | action | 突破一，调用方确认符合条件的反应与间隔 | 生成一个虚境裂隙，上限三个 | [create_rift](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.rift_absorb`<br>虚境裂隙吸收 | action | 突破一且存在可吸收裂隙 | 吸收全部裂隙，每个恢复八点蛇之狡谋 | [absorb](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c1_blades`<br>一命晶刃 | action | 一命且吸收虚境裂隙 | 按吸收数生成晶刃追击 | [c1_on_absorb](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c2_extinction`<br>二命灭的强化 | action | 二命施放极恶技·灭 | 刷新十二点五秒攻击力加成窗口 | [c2_on_extinction](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_grant`<br>六命极恶技层数 | action | 六命吸收裂隙 | 获得极恶技·斩层数，上限三层 | [c6_on_absorb](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_normal`<br>六命普攻追击 | after_hit | 指定七相一闪普攻命中，有层数并确认触发间隔 | 消耗一层并生成三段追击 | [c6_after_normal_hit](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_burst`<br>六命爆发追击 | action | 六命施放尽，有极恶技·斩层数 | 消耗全部层数并按层数生成追击 | [c6_on_burst](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c6_counter`<br>六命受击反击 | action | 六命有层数且收到正伤害 | 消耗一层，本次受伤降至两成并生成三段反击 | [c6_on_incoming_hit](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.c2_attack`<br>灭的攻击力加成 | buffs | 二命强化窗口生效或追击使用有效快照 | 攻击力提高百分之七十 | [extinction_attack_bonus](../../src/gi_simulator/skills/skirk/buffs.py) |
| `character:skirk.c4_attack`<br>四命死河渡断攻击加成 | buffs | 突破四，四命且有死河渡断来源 | 按来源人数提供攻击力百分比加成 | [crossing_attack_bonus](../../src/gi_simulator/skills/skirk/buffs.py) |
| `character:skirk.wither`<br>凋尽伤害加成 | buffs | 凋尽普通攻击已确认消耗次数 | 按吸收裂隙数提供普通攻击伤害加成 | [wither_normal_bonus](../../src/gi_simulator/skills/skirk/buffs.py) |
| `character:skirk.stance_enter`<br>七相一闪与蛇之狡谋 | action | 正常姿态施放点按或长按战技 | 获得四十五点资源，二命额外十点，进入对应姿态 | [enter_seven_phase_stance](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.wither_window`<br>极恶技·灭与凋尽 | action | 七相一闪姿态有蛇之狡谋，施放灭 | 吸收裂隙并开启十次凋尽强化普攻 | [activate_wither_window](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.ruin_resource`<br>极恶技·尽资源强化 | action | 非七相一闪姿态且蛇之狡谋不少于五十 | 消耗资源，超出五十的部分提高爆发伤害，二命提高上限 | [release_havoc_ruin](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.crossing_source`<br>死河渡断来源刷新 | after_hit | 突破四，其他水冰队友造成对应元素命中 | 记录不同角色来源并刷新二十秒持续时间 | [resolve_hit_triggers](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.team_talent`<br>诸武相授 | skill_level_bonuses | 全队均为水冰角色且包括至少一位水与一位冰角色 | 全队元素战技等级提高一级 | [skill_level_bonuses](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.stance_exit`<br>七相一闪结束 | action | 调用方显式结束当前姿态 | 恢复正常姿态，清除七相一闪对应资源和强化 | [build_effects](../../src/gi_simulator/skills/skirk/mechanics.py) |
| `character:skirk.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/skirk/definition.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `character:skirk.death_crossing` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 按来源人数提升攻击天赋倍率 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.wither_consume` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 消耗凋尽次数并按吸收裂隙数增伤 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.rift_create` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 生成一个虚境裂隙，上限三个 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.rift_absorb` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 吸收全部裂隙，每个恢复八点蛇之狡谋 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c1_blades` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 按吸收数生成晶刃追击 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c2_extinction` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 刷新十二点五秒攻击力加成窗口 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c6_grant` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 获得极恶技·斩层数，上限三层 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c6_normal` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 消耗一层并生成三段追击 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c6_burst` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 消耗全部层数并按层数生成追击 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c6_counter` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 消耗一层，本次受伤降至两成并生成三段反击 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c2_attack` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 攻击力提高百分之七十 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.c4_attack` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 按来源人数提供攻击力百分比加成 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.wither` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 按吸收裂隙数提供普通攻击伤害加成 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.stance_enter` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 获得四十五点资源，二命额外十点，进入对应姿态 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.wither_window` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 吸收裂隙并开启十次凋尽强化普攻 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.ruin_resource` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 消耗资源，超出五十的部分提高爆发伤害，二命提高上限 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.crossing_source` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 记录不同角色来源并刷新二十秒持续时间 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.team_talent` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 全队元素战技等级提高一级 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.stance_exit` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 恢复正常姿态，清除七相一闪对应资源和强化 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
| `character:skirk.talent_levels` | 水冰反应 / 姿态生效 / 逐命中 / 显式受击 | 战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级 | 每12帧扣特殊资源；裂隙与六命逐层到期；凋尽6帧、六命14帧门控 | [test_battle.py](../../tests/test_battle.py): test_high_constellation_followups_interleave_and_limit, test_c6_incoming_hit_and_hold_burst, test_independent_skirk_stack_expiry |
