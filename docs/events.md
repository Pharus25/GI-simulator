# 事件、反应类型与能量输出

## 公共类型与计算边界

`Reaction` 在 `models/enums.py` 统一定义所有已登记的反应名称。
`ReactionEvent.reaction` 使用该枚举，仍接受 `'freeze'` 等原有字符串，JSON中的值保持不变。
技能伤害入口的 `reaction` 使用 `AmplifyingReaction` 子集，只接受蒸发和融化；
其他反应可作为事件通知角色与装备，不代表已实现相应伤害公式。

```python
from gi_simulator import Reaction, ReactionEvent, record_combat_events, apply_action_result

event = ReactionEvent(source_id=10000140, reaction=Reaction.FREEZE, elements=['hydro', 'cryo'])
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

## 角色扩展与结算顺序

角色复用 `CHARACTER_SKILLS` 注册表。在角色动作模块中提供可选的 `combat_hooks()`，返回实现所需回调的模块或对象：

```python
def combat_hooks():
    from . import state
    return state
```

回调仅对队伍中已登记的角色分发，接收引擎拥有的请求副本；未实现的回调自动跳过。

| 回调 | 时机与返回值 |
| --- | --- |
| `initialize(request)` | 初始化／校验角色状态 |
| `on_event(request, event, effects)` | 观察一个显式战斗事件，将新效果写入 `effects` |
| `on_health_events(request, events, effects)` | 全批血量变化结算后通知，先通知角色，再通知装备 |
| `buffs(request, index)` | 只读收集该队员的当前增益，返回列表 |
| `statuses(request)` | 只读收集当前战斗状态，返回列表 |

生命值事件保持批量结算，角色和装备会观察到同一批已完成的结果。
普通命中的专属逻辑继续按各自的命中前／命中后阶段处理；此次整合不改变其先后顺序。

状态、回能与星扩散输出统一由 `engine/action_log.py` 格式化，不按角色名筛选。
`buff_log` 中“伤害段”“治疗”记录本次使用的增益，“状态”“新增效果”“能量事件”记录触发结果。
新增效果的日志不表示该效果回溯参与了先前的伤害计算。
