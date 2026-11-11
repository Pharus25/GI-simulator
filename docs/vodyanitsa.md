# 沃雅妮莎

支持普攻四段、重击、三种下落伤害、战技施放、角笛攻击、周期治疗、爆发、战斗天赋与0～6命。
角色键为 `vodyanitsa`，ID 为 `10000140`；`load_character()` 也接受中文名。
她使用法器，可以装备讨龙英杰谭。西风剑供单手剑队友使用。

运行完整示例：

```bash
python -m examples.vodyanitsa
```

## 动作与状态

```python
from gi_simulator import SkirkInputs, SkirkHitInputs, FavoniusInputs, TenacityInputs
from gi_simulator import (
    ActionRequest, PartyMember, HitContext, load_character, load_weapon,
    calculate_action, apply_action_result, switch_active_member, initialize_health,
)
from gi_simulator.skills.vodyanitsa import actions as vodyanitsa

request = ActionRequest(
    action=vodyanitsa.cast_skill(),
    party=[
        PartyMember(character=load_character('vodyanitsa'), constellation=4,
                    weapon=load_weapon('讨龙英杰谭', refinement=5)),
        PartyMember(character=load_character('kaeya'), weapon=load_weapon('西风剑')),
    ],
)
request = initialize_health(request, {"kaeya": .35})
result = calculate_action(request)
request = apply_action_result(request, result)
request, switch_events = switch_active_member(request, 1)
request.action = vodyanitsa.cast_healing_tick()
result = calculate_action(request)
request = apply_action_result(request, result)
```

单段伤害函数包括 `normal_attack_1()`～`normal_attack_4()`、`charged_attack()`、`plunge_collision()`、
`low_plunge()`、`high_plunge()`、`skill_initial()`、`horn_tick()`、`burst()`。
对应的 `cast_*()` 返回动作；战技施放使用 `cast_skill()`，治疗使用 `cast_healing_tick()`。
单段接口读取技能倍率；队伍状态、次数消耗及命座触发由 `calculate_action()` 结算。

施放战技建立 `VodyanitsaState`，返回角笛攻击和治疗两种 `periodic_effects`。调用方按其间隔执行，
不自动运行周期动作。周期动作使用状态内已结算的技能等级，避免重复应用命座和丝柯克天赋加级。
未激活遥久之歌时执行周期动作会报错。治疗与抗打断状态始终指向执行时的前台。

领唱25层、重唱10层是队伍共享次数池，分别供前台、后台的合格伤害消耗。命中逐段消耗，未命中不消耗。
普通水冰伤害需标明 `damage_type`；未知伤害类型不会消耗次数。层数有效期30秒，与遥久之歌独立。
增益按当前生命上限计算：水冰基础伤害附加 `min(max(HP-40000, 0), 25000) * 0.14`；
星扩散附加系数为0.26。风旋存在或引爆后窗口内，只消耗星扩散分支的次数。

水冰减抗在命中后施加；二命窗口在角笛攻击后开启。新效果不影响刚触发它的伤害。
二命水冰暴伤默认只对当前前台生效，六命扩展到全队；六命增伤在遥久之歌期间生效。
四命按治疗前生命比例判断40%边界，缺少目标血量时会报错；使用 `initialize_health()` 初始化全队。
一命按本次治疗前的生命上限产生固定攻击力增益，四命增加的生命上限作用于后续结算。
四命三层独立记录ID；满层再触发时替换最早一层。上限变化保持当前生命比例，不产生虚假治疗事件。

## 西风、千岩与切人

- 西风：逐段传入 `HitContext(critical=True, equipment_inputs={owner_id: {"weapon:favoniussword": FavoniusInputs(ready=True, proc=True)}})`。
  精炼5默认概率成功，无须 `proc`；精炼1～4须显式给出概率判定结果。
  持有者必须前台且命中。输出3枚无元素微粒事件，**不修改能量**；调用方处理拾取、充能和前后台分配。
- 千岩四件：战技命中传入 `HitContext(equipment_inputs={owner_id: {"artifact:tenacityofthemillelith": TenacityInputs(ready=True)}})` 确认0.5秒触发资格；
  `False` 跳过触发，缺省时报错。后台可触发，产生全队3秒攻击与护盾强效增益。
- 讨龙：持有者通过 `switch_active_member()` 切出时，直接登场者获得10秒增攻。
  冷却记录为 `equipment_states[持有者ID].effect('weapon:thrillingtalesofdragonslayers').ready=False`。
  确认20秒冷却结束后，将其设回 `True`；增攻到期与冷却结束是两件事。
- `energy_events` 统一报告 `particles`、`direct_energy`、`expected_energy`。
  `applied=True` 表示对应回能已经写入返回的能量状态；期望值只用于统计。
  `apply_action_result()` 携带状态，不自动拾取微粒或执行待处理回能。
  `HitContext` 和 `combat_events` 不会被当作持久触发携带，详见[事件说明](events.md)。

## 绘卷与外部事件

```python
from gi_simulator import ReactionEvent, NightsoulBurstEvent, record_combat_events

result = record_combat_events(request, [
    ReactionEvent(source_id="vodyanitsa", reaction='freeze', elements=['hydro', 'cryo']),
])
request = apply_action_result(request, result)
```

`record_combat_events()` 按列表顺序处理事件，不执行请求中已有的技能。
也可将事件放在 `ActionRequest.combat_events`，此时在该动作伤害与治疗结束后处理。
需要逐段插入事件时，用单段动作并在两次动作之间调用此入口。

绘卷仅由持有者触发的、涉及持有者元素的反应激活；普通水冰命中不会自动推断冻结。
四件分别产生12%／15秒与夜魂加持下额外28%／20秒的元素增伤。
只有调用方确认持有者处于夜魂加持时才传 `nightsoul_blessing=True`，沃雅妮莎自身不会获得此状态。
二件响应 `NightsoulBurstEvent(source_id=实际触发者ID)`，产生持有者6点直接回能。
事件入口信任外部观察，不实现其他角色的夜魂资格、夜魂计量或反应附着。

同类讨龙、千岩、同元素且同部分的绘卷增益互斥，取仍有效的最高值；不同来源分别保留，
强效果到期后仍有效的弱效果可继续生效。普通手写 `Buff` 仍然累加。

## 星扩散与到期

```python
from gi_simulator import VortexEvent, StellarDamageEvent, expire_vodyanitsa, get_character_report

# Only load the external reaction source's panel; its skills are not simulated here.
request.party.append(PartyMember(character=load_character('vesna')))
result = record_combat_events(request, [
    VortexEvent(kind='vortex_created', source_id="vesna"),
    StellarDamageEvent(source_id="vesna", base_damage=1000),
])
request = apply_action_result(request, result)
print(get_character_report(result, "vodyanitsa").stellar_modifiers)
request = expire_vodyanitsa(request, 'song')
```

风旋事件支持 `starlight_created`、`vortex_created`、`vortex_detonated`、`radiance_entered`。
遥久之歌期间的 `ReactionEvent(reaction='stellar_swirl', ...)` 也可创建流荡风旋。
施放战技会转换已记录的星辉风旋。`radiance_entered` 输出延长4秒的状态事件；调用方更新外部辉映状态。

`StellarDamageEvent.base_damage` 是外部提供的、尚未应用沃雅妮莎修正的基础反应伤害。
返回 `StellarModifier` 保留该值，并给出附加基础伤害、暴伤增量、擢升和当前风减抗。
其中百分比字段以小数比例输出，例如0.25；这些不同乘区须由外部反应公式分别处理。
接口不把星扩散套入普通技能的防御倍率，也不输出伪造的最终反应伤害。

`expire_vodyanitsa()` 返回新请求，支持 `song`、`lead`、`chorus`、`c2`、`c1`、
`water_ice_shred`、`anemo_shred`、`vortex`、`vortex_afterglow`、`starlight`；
四命使用 `expire_vodyanitsa(request, 'c4', layer_id=层ID)`，层ID见状态事件和 `c4_layers`。
清除遥久之歌不会清除尚未到期的30秒次数池或其他独立窗口。

普通装备效果到期时，从成员 `buffs` 删除对应 `AppliedEffect`，用 `source_id`、`effect_id` 精确选择。
绘卷效果ID为 `scroll.12.hydro` 等，12%和28%须分别到期；千岩为 `tenacity`，讨龙为 `thrilling_tales`。
`combat_statuses` 中的抗打断和面板 `shield_strength` 仅描述状态，不执行受击硬直或护盾消耗模拟。

数据来自固定的 genshin-db 提交；链接词条的补充机制直接实现于角色的 `state.py`，
参考来源和描述校验哈希保存在 `actions.py`。离线数据和来源哈希位于测试 fixtures。
