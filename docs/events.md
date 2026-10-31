# 事件、反应类型与能量输出

## 公共类型与计算边界

`Reaction` 在 `models/enums.py` 统一定义所有已登记的反应名称。
`ReactionEvent.reaction` 使用该枚举，仍接受 `'freeze'` 等原有字符串，JSON中的值保持不变。
技能伤害入口的 `reaction` 使用 `AmplifyingReaction` 子集，只接受蒸发和融化；
其他反应可作为事件通知角色与装备，不代表已实现相应伤害公式。

```python
from gi_simulator import Reaction, ReactionEvent, record_combat_events, apply_action_result

event = ReactionEvent(source_id="vodyanitsa", reaction=Reaction.FREEZE, elements=['hydro', 'cryo'])
result = record_combat_events(request, [event])
request = apply_action_result(request, result)
```

`record_combat_events()` 按顺序处理事件，不执行请求内的技能。
动作上的 `combat_events` 则在该动作伤害与治疗结束后处理。
声明伤害入口的蒸发／融化不会自动生成反应事件；反应事件也不会自动修改当前技能的伤害倍率。

`StateEvent` 的定义统一放在 `models/events.py`，描述状态变化；
`HealthEvent` 仍放在 `models/health.py`，记录结算后的实际血量变化。
逐段命中条件 `HitContext` 与 `ActionRequest` 一起定义在 `models/actions.py`。
风旋、星扩散输入及修正结果归入 `skills/vodyanitsa/models.py`；回能输出 `EnergyEvent` 与通用事件一起定义在 `models/events.py`。
原来的顶层导出保留，可以继续使用 `from gi_simulator import HitContext, StateEvent`。
`models/combat_state.py` 已删除，原先直接从该模块导入的代码须改用顶层导出或上述定义位置。

## 统一回能输出

`ActionResult.energy_events` 汇总装备与角色的回能。`amount` 的单位由 `kind` 决定：

| kind | amount含义 | 调用方处理 |
| --- | --- | --- |
| `particles` | 微粒数量 | 结合拾取者、充能和前后台状态计算能量 |
| `direct_energy` | 实际直接回能点数 | `applied=False` 时尚未写入能量状态；`True` 时只读取已返回的状态 |
| `expected_energy` | 期望回能点数 | 用于统计，不作为确定事件修改实际能量 |

西风产球、绘卷直接回能、爱可菲四命的实际／期望回能均通过此列表报告。
芙宁娜四命保留原有即时更新能量状态的行为，并输出 `applied=True` 的实际回能事件；
达到能量上限时没有新的回能事件。

爱可菲的 `constellations.energy_restored`、`expected_energy` 保留为兼容摘要，
与对应的 `energy_events` 表达同一次结果，不能再次累计。
`apply_action_result()` 携带已计算的能量状态，不自行拾取微粒或执行待处理回能，也不重复处理已应用事件。

## 角色扩展与队伍通知

队伍结算通知 `DamageResolvedEvent`、`HealingResolvedEvent` 与外部事件统一定义在
`models/events.py`；面向目标的治疗结果 `TargetHealingResult` 定义在 `models/healing.py`。

角色与装备通过显式注册接入，见 [扩展开发说明](extensions.md)。
`CharacterHooks` 声明类型明确的可选回调；各阶段优先级放在 `order` 字段。
同优先级的角色按 ID 排序，装备按队伍位置、武器/圣遗物类别和键排序。
角色现有命中前顺序为丝柯克、芙宁娜、沃雅妮莎、爱可菲，命中后顺序保持不变。

| 钩子 | 附加参数 | 时机 |
| --- | --- | --- |
| `initialize` | 无 | 初始化和验证角色状态 |
| `validate_request` | 无 | 检查角色专属请求约束，不初始化状态 |
| `prepare_action` | `effects` | 构建动作后、应用立即效果前 |
| `validate_action` | `contexts` | 主体伤害段与命中信息对应后 |
| `before_hit` | `resolution, context, effects` | 已确认命中的每段伤害前 |
| `after_hit` | `resolution, context, effects, health_events` | 施法者装备命中后处理之后 |
| `after_damage_phase` | `effects` | 所有主体伤害结束后 |
| `prepare_healing` | `phase, effects` | 保存整批治疗前快照 |
| `modify_healing` | `phase, healing, target_index, effects` | 每个目标的理论治疗计算后 |
| `after_healing` | `phase, effects` | 整批血量结算后 |
| `after_action` | `effects` | 角色治疗后处理之后 |
| `finalize_action` | `effects` | 外部事件处理后生成报告 |
| `validate_switch` | `active_index` | 切换前台前 |
| `on_party_damage` | `event, effects` | 原有命中后处理之后，应用本段新 Buff 之前 |
| `on_party_healing` | `event, effects` | 原有角色、装备治疗后处理之后，外部事件之前 |
| `on_health_events` | `events, effects` | 同批血量结算完成后，先角色再全队装备 |
| `on_event` | `event, effects` | 处理显式外部战斗事件 |
| `buffs` | `index` | 只读返回成员当前 Buff 列表 |
| `statuses` | 无 | 只读返回战斗状态列表 |
| `skill_level_bonuses` | 无 | 返回队伍战技等级加成列表 |

`HitResolution` 的技能依次传递，Buff 追加，天赋倍率相乘，附加基础伤害相加。
`HealingPhase.snapshots` 按角色 ID 保存治疗前快照。

`DamageResolvedEvent` 每个成功命中的主体伤害段产生一次，包括零伤害；未命中不产生。
`hit_index` 是从零开始的原始段序号，保留跳过的未命中位置。
`critical` 是调用方确认的实际暴击，不从期望伤害推断。
通知中的技能和结果是独立副本，不能回写已完成的计算。

`HealingResolvedEvent` 按整个动作的治疗目标广播一次。`healings` 保留理论治疗；
`health_events=None` 表示未启用实际血量，空列表与未知血量含义不同。
治疗通知中新产生的持续 Buff 用于下一次动作，不能倒灌至本次治疗。

这两个通知仅由队伍动作计算产生，不属于 `CombatEvent`，不能通过
`record_combat_events()` 手工注入。独立伤害和治疗计算不触发队伍通知。
`StateEvent` 是状态变化日志，不会递归触发其他事件；追加攻击仍由调用方显式执行。

`buff_log` 中伤害与治疗行记录实际使用的增益，状态、新增效果和能量行记录触发结果。
角色专属报告位于 `character_reports[角色ID]`；报告不作为持续状态传递。
