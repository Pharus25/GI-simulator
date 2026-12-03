# character:aloy 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:aloy.skill`<br>冰尘雪野 | action / after_hit / battle adapter | 施放元素战技投掷冰尘弹并分裂为冷冻炸弹（支持 travel、bomblets、bomb_delay 参数） | 第 20 帧出手锁面板；冰尘弹于 20 + travel 帧命中（1U 冰、无附着冷却），产 5 个冰元素微粒；冷冻炸弹于 20 + travel + bomb_delay + 6×(i+1) 帧命中（1U 冰、标准附着冷却）；降低敌人攻击力的减益不模拟（引擎不模拟敌方伤害） | [build_effects](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.coil`<br>冰尘雪野·线圈 | after_hit / buffs / battle adapter | 冰尘弹或冷冻炸弹命中敌人，且未处于冰驰状态、不在 0.1 秒（6 帧）线圈获取冷却中 | 获得 1 层线圈（1～3 层按战技等级提高普通攻击伤害，命中时实时读取）；集满 4 层时清除全部线圈并进入冰驰；退场 30 秒后清除未转化的线圈 | [after_hit](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.rushing_ice`<br>冰尘雪野·冰驰 | before_hit / buffs / battle adapter | 集满 4 层线圈后进入冰驰状态，持续 10 秒（退场不解除） | 将埃洛伊普通攻击转为冰元素伤害（1U、标准附着冷却，放箭帧判定）并按战技等级提高普通攻击伤害（命中时实时读取）；期间无法获得新的线圈层数 | [before_hit](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.aimed`<br>快速射击·瞄准射击 | action / battle adapter | 重击瞄准射击（hold=0 物理瞄准；hold=1 满蓄力冰箭，支持 travel 参数） | 满蓄力冰箭于第 86 帧放箭锁面板、86 + travel 帧命中，造成 1U 冰元素重击伤害（无附着冷却）；弱点必暴不模拟 | [build_effects](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.burst`<br>曙光预言 | action | 施放元素爆发（消耗 40 能量、冷却 12 秒） | 第 0 帧锁面板，第 100 帧造成 2U 冰元素范围爆发伤害（标准附着冷却） | [build_effects](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.a1`<br>战斗覆盖 | after_hit | 突破一，埃洛伊获得冰尘雪野的线圈效果（包含触发冰驰的第 4 层） | 埃洛伊攻击力提高 16%，队伍中其他角色攻击力提高 8%，持续 10 秒（可锁面板） | [after_hit](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.a4`<br>强力攻击 | buffs / battle adapter | 突破四，埃洛伊处于冰尘雪野的冰驰状态下 | 进入冰驰时即获得 1 层（3.5% 冰元素伤害加成），此后每 1 秒（60 帧）额外提升 3.5%，至多 10 层（35%，可锁面板） | [collect_buffs](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.expire`<br>埃洛伊状态到期 | expiry | 线圈获取冷却、退场 30 秒线圈清除或冰驰状态到期 | 复位线圈冷却、清除线圈或结束冰驰并清空突破四层数 | [expire](../../src/gi_simulator/skills/aloy/mechanics.py) |
| `character:aloy.talent_levels`<br>队伍天赋等级 | talent_bonus | 输入为基础等级；普攻或战技受队伍天赋加成（埃洛伊无可用命座，不因命座加级） | 计入队伍普攻/战技等级加成，总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/aloy/definition.py) |
