# 装备效果管理（无时间轴）

装备动态效果通过 `gi_simulator.equipment` 统一收集和触发。原始数值读取与校验保留在 `data/`；装备构建、属性转换和效果实现集中在 `equipment/`；Enka 展柜访问和配装导入放在 `integrations/enka.py`。各装备实现不保存可变战斗状态。

## 目录与职责

```text
src/gi_simulator/
├── equipment/
│   ├── models.py                        # 按持有者保存的装备状态及触发条件
│   ├── types.py                         # 上下文、默认空钩子、效果描述
│   ├── registry.py                      # 武器/套装标识 → 效果实现
│   ├── runtime.py                       # 收集 buff、选择持有者、分发事件
│   ├── common.py                        # 资源读取
│   ├── weapons/
│   │   ├── builds.py                    # 武器构建、基础属性、摘要
│   │   ├── adapters.py                  # 旧版战斗计算接口适配
│   │   ├── splendor.py
│   │   ├── symphonist_of_scents.py
│   │   └── azurelight.py
│   └── artifacts/
│       ├── builds.py                    # 配装构建、词条分配、摘要
│       ├── stats.py                     # 主副词条和静态套装属性转 Buff
│       ├── golden_troupe.py
│       └── finale_of_deep_galleries.py
├── models/combat_state.py               # 通用命中上下文和状态事件
├── engine/effects.py                    # 应用装备状态变化与显式切人
├── integrations/enka.py                # 展柜获取、Enka 圣遗物导入
└── data/                               # 固定版本上游数据及校验
```

常用函数仍可从 `gi_simulator` 顶层导入，包括 `load_weapon`、`artifacts_from_stats`、`artifacts_from_rolls`、`artifacts_from_enka` 和 `fetch_enka_characters`。内部引用改用上述目录，原根目录的 `artifacts.py`、`weapons.py` 已移除。

角色机制继续由 `skills/` 负责。装备模块返回 `Buff`、`AppliedEffect`、类型化状态更新和 `StateEvent`，由引擎应用；不直接修改请求，也不调用伤害计算器。注册表中的处理器可以共享，因为它们不保存持有者状态。

## 入口与执行顺序

| 入口 | 调用时机 | 当前用途 |
| --- | --- | --- |
| `collect_buffs` | 伤害、治疗或日志读取 | 香韵奏者前后台攻击、苍耀、圣遗物词条及条件增伤 |
| `on_cast` | 角色行动解析完成、第一段伤害之前 | 苍耀战技触发 |
| `after_damage` | 每一段实际命中结算后 | 深廊终曲禁用另一类增伤 |
| `after_healing` | 当前 action 的治疗全部计算完毕 | 香韵奏者按治疗者、受治疗者去重产生甘美回奏 |
| `on_switch` | 调用者显式切人 | 黄金剧团登场保留与离场清理 |

`collect_buffs` 不消耗层数、不刷新持续时间、不修改状态。`damage_type=None` 用于治疗/面板读取，不检查仅影响伤害的套装条件。普通攻击与爆发检查深廊终曲时才需要当前元素能量。

伤害和治疗计算把装备 buff 与其他 buff 一起交给属性计算，避免武器被动重复叠加。直接调用 `resolve_stats` 的旧面板代码仍会自动读取武器被动；已经自行收集装备 buff 的内部调用传 `include_weapon_buffs=False`。

苍耀在本次施放的伤害前开启，即使施放没有命中也会开启。深廊终曲在每段伤害后更新，后续段读取新状态。治疗触发的新攻击力效果放在 `ActionResult.applied_effects`，不倒灌到本次治疗；调用 `apply_action_result` 后才用于后续 action。日志读取治疗触发前的状态。

自定义 `Skill` 要触发苍耀，需要显式 `cast_type='skill'`；战技类型的持续伤害不能当作重新施放，追加攻击也不触发施放钩子。

## 持有者与类型化状态

```python
from gi_simulator import EquipmentState, AzurelightState, FinaleState, GoldenTroupeState

state = EquipmentState(
    energy=0,
    azurelight=AzurelightState(active=True),
    finale=FinaleState(normal_blocked=False, burst_blocked=True),
    golden_troupe=GoldenTroupeState(recent_switch=False),
)
```

队伍请求通过 `equipment_states[角色ID]` 保存状态；单段请求使用 `equipment_state`，治疗请求分别使用 `caster_equipment_state` 和 `target_equipment_state`。同一装备的不同持有者互不共享状态，未装备的效果不会因状态中有标记而触发。

当前没有时间推进。调用者确认到期后清除对应状态：

```python
state.azurelight.active = False             # 苍耀12秒窗口结束
state.finale.burst_blocked = False          # 爆发增伤的6秒禁用结束
state.golden_troupe.recent_switch = False   # 黄金剧团登场2秒保留结束
```

元素能量仍由调用者更新。丝柯克的元素能量固定视为零，蛇之狡谋属于角色资源。

## 显式切人

```python
from gi_simulator import (
    ActionRequest, PartyMember, artifacts_from_stats, load_character,
    calculate_action, apply_action_result, switch_active_member,
)
from gi_simulator.skills import escoffier

artifacts = artifacts_from_stats(
    main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
    substats={}, sets={'goldentroupe': 4},
)
request = ActionRequest(
    action=escoffier.cast_skill_tick(),
    party=[PartyMember(character=load_character('escoffier'), artifacts=artifacts),
           PartyMember(character=load_character('kaeya'))],
)
request, events = switch_active_member(request, 1)
# 爱可菲仍是本次技能的施法者，处于后台；战技增伤自动合计70%。
result = calculate_action(request)
request = apply_action_result(request, result)
request, events = switch_active_member(request, 0)
# 爱可菲登场，返回持续2秒的状态事件；前台战技仍享受额外25%。
request.equipment_states[10000112].golden_troupe.recent_switch = False
# 调用者确认窗口结束后，前台战技增伤恢复为45%。
```

切人返回独立请求，不修改输入；不更换 `caster_index` 或动作，不执行攻击。再次选择当前前台角色不会刷新登场效果。丝柯克必须先显式结束七相一闪才能切出。

直接设置 `active_index` 适合构造一个观测快照，会影响后台判断，但不触发登场事件。构造“刚登场”快照时可直接设置 `recent_switch=True`。

## 兼容与迁移

- `weapons.weapon_buffs` 和 `healing_weapon_effects` 保留为兼容入口，规则实现已迁移。
- `EquipmentState(azurelight_active=True, finale_burst_blocked=True)`、旧属性读取和赋值仍支持；新的 `model_dump()` 输出分组结构。若同时传入相互矛盾的新旧字段会报错。
- 苍耀与深廊终曲的状态事件仍使用原事件键 `azurelight_active`、`finale_normal_blocked`、`finale_burst_blocked`；分别映射到上述子状态字段。黄金剧团事件键为 `golden_troupe.recent_switch`。
- 黄金剧团后台加成已自动处理，旧代码需要删除手动补入的额外25% Buff。自定义 Buff 没有可靠的装备身份，程序不会根据名字猜测并删除它。
- 圣遗物展示数据保留 `automatic` 和 `manual` 键以兼容原结构；`manual` 中的条件描述已指向装备状态，不表示必须自行添加 Buff。

## 新增装备

1. 在数据层注册并校验装备数值和描述。
2. 在对应目录添加 `EquipmentEffect` 子类，只覆盖需要的钩子；在 `registry.py` 注册，套装同时注明最低件数。
3. 只有确实需要跨 action 记忆时才添加类型化子状态。状态变更通过 `StateChange` 返回，持续时间通过 `StateEvent` 声明，buff 通过 `AppliedEffect` 返回；计算时的被动增益直接返回 `Buff`。
4. 补充条件边界、事件顺序、持有者隔离、重复读取不改变状态的测试。

本次没有通用计时器、自动过期、帧调度或通用追加攻击调度。以后引入时间轴时，可以消费这里声明的持续时间和触发事件。
