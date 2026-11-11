# 芙宁娜与生命值模拟

支持 C0～C6、荒芒形态、三位沙龙成员、歌者、战斗固有天赋和静水流涌之辉 R1～R5。倍率来自项目 manifest 固定版本；技能/命座描述有指纹校验。

歌者治疗参数集中声明在角色 `DEFINITION.extra_parameters` 中：`singer_heal_percent` 对应 `combat2/param9`，`singer_heal_flat` 对应 `combat2/param10`。`load_skill_parameters("furina", level=10)` 可查询这两个字段，实际治疗也通过同一映射按生效战技等级读取。比例字段使用小数比例；传给 `Healing.multiplier` 时转换为百分数。固有天赋和六命的固定治疗系数分别使用角色常量 `PASSIVE_HEAL_PERCENT = 2`、`C6_HEAL_PERCENT = 4`，单位为百分数。

## 调用方式

先构造 `ActionRequest`，再调用 `initialize_health(request, ratios={"furina": 比例})`，也可使用角色 ID，未指定的队员满血。返回独立请求；当前生命值保存在 `health_states`。`calculate_action()` 返回结果后，通过 `apply_action_result()` 携带全部状态到下一动作。

`furina.cast_skill()`、`cast_burst()`、`cast_usher()`、`cast_chevalmarin()`、`cast_crabaletta()`、`cast_singer_tick()`、`cast_passive_tick()`、`cast_c6_healing_tick()` 是显式动作；普通攻击、重击、下落和始基力也有 `cast_*` 接口。直接单段 `calculate_damage()` 只计算所提供的倍率与 Buff；角色事件应走 `calculate_action()`。

重击按切换前形态结算攻击后切换荒芒，已有召唤物共用原持续窗口，不重置持续时间。切换后调用对应阵容的 tick。始基力攻击由调用者通过 `cast_arkhe()` 单独执行，不自动插入普攻。

## 时间与触发

不内置时钟。`FurinaTriggers(arkhe_ready=..., c4_ready=..., c6_ready=...)` 显式确认始基力间隔、四命 5 秒间隔、六命 0.1 秒间隔。四命需要 `EquipmentState(energy=...)`，回能上限为 60。六命的六次触发只在合格攻击实际命中时消耗。

四命的实际回能同时报告在 `energy_events`，`applied=True` 表示它已写入返回的能量状态。
调用方携带该状态后不应再次加能量；已满能量时不产生回能事件。详见[事件说明](events.md)。

专武通过 `equipment_inputs[持有者ID]["weapon:splendoroftranquilwaters"] = SplendorTriggers(self_ready=..., teammate_ready=...)` 确认两类 0.2 秒间隔；同一动作内每类最多消费一次确认。没有实际血量变化不叠层。`apply_action_result()` 清空这些逐动作资格。

持续攻击与治疗通过 `PeriodicEffect` 描述；上游没有提供基础间隔时 `interval=None`，不猜测召唤物攻速。歌者的固有天赋间隔缩减使用 `interval_multiplier` 描述；生命值变化后，调用方应重新计算其当前间隔。六命持续治疗的 `duration` 表示累计延长的窗口；调用方负责经过时间和剩余窗口。

到期调用 `expire_furina(request, window)`，window 为 `burst`、`salon`、`c6`、`c6_healing` 或 `passive_healing`。`c6` 到期不清除已经触发的持续治疗。专武到期调用 `expire_splendor(request, source_id, 'skill'或'hp')`。

## 生命值结算约定

伤害先使用当前状态计算，随后进行该次命中的扣血与触发；沙龙成员以攻击前严格高于 50% 的队员数量强化伤害。全队治疗使用同一批次开始时的状态计算，然后统一产生生命值事件。新增气氛值不会追溯增强本次治疗。

`HealingResult.amount` 仍是理论治疗量；`health_events` 另外记录有效量、溢出量、来源和变化前后血量。气氛值只统计实际变化；非芙宁娜来源的前台溢出治疗触发独舞，独舞按每位目标自身生命值上限计算。

生命值上限变化按保持当前生命比例同步，不作为额外扣血/治疗事件，不再次触发气氛值或专武。这是本模拟器明确采用的建模约定。单次结算不模拟死亡、复活、怪物行动、附着与反应 ICD。

外部受伤或治疗可通过 `apply_health_changes(request, [HealthChange(...)])` 注入，返回 `(新请求, 生命值事件, 附加效果)`。调用者需保存返回的周期效果；重复目标按输入顺序结算，不同目标的单次批次变化与队员排列无关。

## 示例和验证

运行 `python -m examples.furina` 查看爆发、沙龙扣血、爱可菲全队治疗及后续伤害。运行 `python -m pytest tests/test_furina.py` 验证角色及生命值联动。


## 完整初始化与连续动作

以下代码块按本页顺序运行。后面的各分支从 `new_request()` 新建场景，避免混用上一段的血量与触发状态。

```python
from gi_simulator import (
    ActionRequest, PartyMember, EquipmentState, FurinaTriggers, SplendorTriggers,
    HealthChange, initialize_health, apply_health_changes, apply_action_result,
    calculate_action, load_character, load_weapon, artifacts_from_stats,
    expire_furina, expire_splendor,
)
from gi_simulator.skills.furina import actions as furina
from gi_simulator.skills.escoffier import actions as escoffier

from gi_simulator import resolve_character_id
FURINA_ID = resolve_character_id("furina")

def new_request(cons=0, with_weapon=False):
    artifacts = artifacts_from_stats(
        main_stats=dict(sands="hp_percent", goblet="hydro_damage_bonus", circlet="crit_rate"),
        substats={}, sets={"goldentroupe": 4},
    )
    request = ActionRequest(
        action=furina.cast_burst(),
        party=[
            PartyMember(character=load_character("furina"), constellation=cons,
                        artifacts=artifacts,
                        weapon=load_weapon("静水流涌之辉") if with_weapon else None),
            PartyMember(character=load_character("escoffier")),
        ],
        equipment_states={FURINA_ID: EquipmentState(energy=0)},
    )
    return initialize_health(request)

def step(request, action, **changes):
    # 一起更新施法者和动作，避免中间状态的归属校验失败。
    request = request.model_copy(deep=True, update={"action": action, **changes})
    result = calculate_action(request)
    return apply_action_result(request, result), result

request, result = step(new_request(), furina.cast_burst())
request, result = step(request, furina.cast_skill())
request, result = step(request, furina.cast_usher())
print(request.character_states[FURINA_ID].fanfare)
for event in result.health_events:
    print(event.target_id, event.before, event.after, event.effective)
request, result = step(request, escoffier.cast_burst(), caster_index=1)
print(request.character_states[FURINA_ID].fanfare)
```

## 全部攻击与治疗接口

| 功能 | 动作接口 | 条件/结果 |
| --- | --- | --- |
| 普攻四段 | `cast_normal_attack_1()`～`cast_normal_attack_4()` | 每次调用一段，不自动衔接 |
| 重击 | `cast_charged_attack()` | 按原形态结算后切换荒芒 |
| 下落 | `cast_plunge_collision()`、`cast_low_plunge()`、`cast_high_plunge()` | 碰撞与落地分开计算 |
| 始基力 | `cast_arkhe()` | 独立调用并确认 `arkhe_ready`；不消耗六命次数 |
| 战技 | `cast_skill()` | 荒性有初始伤害；芒性只有歌者；开启召唤状态 |
| 沙龙成员 | `cast_usher()`、`cast_chevalmarin()`、`cast_crabaletta()` | 对应乌瑟勋爵、海薇玛夫人、谢贝蕾妲小姐；荒性且召唤有效 |
| 歌者治疗 | `cast_singer_tick()` | 芒性且召唤有效；治疗前台 |
| 爆发 | `cast_burst()` | 初始伤害后建立新气氛值窗口 |
| 独舞治疗 | `cast_passive_tick()` | 非自身来源的前台溢出治疗触发窗口后调用 |
| 六命持续治疗 | `cast_c6_healing_tick()` | 荒性六命命中触发治疗窗口后调用 |

攻击单段接口去掉 `cast_` 前缀；战技初始伤害为 `skill_initial()`。它们返回 `Skill`，不自动运行形态切换、扣血等动作流程。`level` 默认 10，基础等级通过 C3/C5 加级；已包含加级使用 `level_mode="final"`。持续召唤物读取施放战技时保存的最终等级，不通过 tick 的 `level` 重设等级。

### 芒性歌者、始基力与独舞

```python
pneuma, _ = step(new_request(), furina.cast_skill())
pneuma, _ = step(pneuma, furina.cast_charged_attack())
print(pneuma.character_states[FURINA_ID].alignment)  # pneuma
pneuma, healing = step(pneuma, furina.cast_singer_tick())
pneuma, arkhe = step(pneuma, furina.cast_arkhe(), character_inputs={"furina": FurinaTriggers(arkhe_ready=True)})

# 全队满血时爱可菲爆发产生溢出，且当前前台为芙宁娜。
passive, result = step(new_request(), escoffier.cast_burst(), caster_index=1)
print(passive.character_states[FURINA_ID].passive_healing_active)
passive, result = step(passive, furina.cast_passive_tick(), caster_index=0)
print([item.healing.amount for item in result.healings])
```

荒芒可以用状态快照初始化，但持续模拟应通过重击切换。`PeriodicEffect` 是后续动作描述，并不是本次已执行的治疗。

## 命座的具体使用

| 命座 | 使用方法与观察字段 |
| --- | --- |
| C1 | `constellation>=1` 后施放爆发自动获得 150 气氛值，上限增加 100 |
| C2 | 血量变化叠气氛值速度自动变为 3.5 倍；`overflow` 记录溢出进度，最多 400，换算最多 140% 生命值加成 |
| C3 | 爆发基础等级自动 +3 |
| C4 | 沙龙命中/歌者治疗前声明 `c4_ready`；确认成功时恢复至多 4 能量，上限 60 |
| C5 | 战技基础等级自动 +3 |
| C6 | 战技开启六次强化窗口；合格攻击命中前声明 `c6_ready`，荒性延长持续治疗，芒性追加伤害并扣队伍当前生命值 |

```python
c2, _ = step(new_request(cons=2), furina.cast_burst())
hp = c2.health_states[FURINA_ID]
c2, events, effects = apply_health_changes(c2, [
    HealthChange(source_id=FURINA_ID, target_id=FURINA_ID,
                 amount=-hp.maximum * 0.1, reason="drain"),
])
print(c2.character_states[FURINA_ID].fanfare)  # 150 + 35

c4, _ = step(new_request(cons=4), furina.cast_skill())
c4, _ = step(c4, furina.cast_usher(), character_inputs={"furina": FurinaTriggers(c4_ready=True)})
print(c4.equipment_states[FURINA_ID].energy)

c6, _ = step(new_request(cons=6), furina.cast_skill())
c6, result = step(c6, furina.cast_normal_attack_1(), character_inputs={"furina": FurinaTriggers(c6_ready=True)})
print(c6.character_states[FURINA_ID].c6_remaining)  # 5
c6, result = step(c6, furina.cast_c6_healing_tick())
# 这次重击仍使用荒性，结算后才切到芒性。
c6, _ = step(c6, furina.cast_charged_attack(), character_inputs={"furina": FurinaTriggers(c6_ready=True)})
c6, result = step(c6, furina.cast_normal_attack_1(), character_inputs={"furina": FurinaTriggers(c6_ready=True)})
print(result.damages[0].breakdown.additive_base_damage)
```

资格 `False` 表示当前间隔不允许触发，`None` 表示未声明，实际需要判断时会报错。使用 `apply_action_result()` 后下一动作要重新声明资格。六命未命中不会消耗次数；下坠碰撞不触发六命命中分支。计数、伤害类型与实际结果分别查看 `c6_remaining`、`damages`、`health_events`、`periodic_effects`。

## 专武、后台与到期操作

```python
weapon_request, _ = step(new_request(with_weapon=True), furina.cast_skill())
weapon_request, result = step(weapon_request, furina.cast_usher(), active_index=1, equipment_inputs={FURINA_ID: {'weapon:splendoroftranquilwaters': SplendorTriggers(self_ready=True, teammate_ready=True)}})
print(weapon_request.equipment_states[FURINA_ID].effect('weapon:splendoroftranquilwaters'))
# 以下调用代表调用方已经确认相应窗口到期。
weapon_request = expire_splendor(weapon_request, "furina", "skill")
weapon_request = expire_splendor(weapon_request, "furina", "hp")
c2 = expire_furina(c2, "burst")
c6 = expire_furina(c6, "c6")
c6 = expire_furina(c6, "c6_healing")
passive = expire_furina(passive, "passive_healing")
pneuma = expire_furina(pneuma, "salon")
```

专武的 `skill_stacks` 上限 3，`hp_stacks` 上限 2，生命值没有实际变化时不叠层；专武后台仍触发。切人事件用 `switch_active_member()`，不改变施法者；黄金剧团的刚登场窗口按 README 管理。

| `FurinaState` 字段 | 保存内容 |
| --- | --- |
| `alignment` | `ousia` 荒性或 `pneuma` 芒性 |
| `salon_active`、`skill_level` | 召唤有效状态、施放时最终等级 |
| `burst_active`、`burst_level` | 爆发有效状态、施放时最终等级 |
| `fanfare`、`overflow` | 当前气氛值、C2 溢出进度 |
| `c6_remaining`、`c6_healing_duration` | 强化剩余次数、累计治疗窗口 |
| `passive_healing_active` | 独舞治疗窗口是否有效 |

持续治疗窗口不会自行递减；重复调用 tick 表示调用方确认又到了一次合法治疗时点。到期助手返回新请求，必须接收返回值。
