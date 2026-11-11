# 丝柯克：动作、状态与装备

当前实现是确定性的单次 action 计算器，支持丝柯克 C0–C6、苍耀 R1–R5、深廊终曲。它不运行战斗时间轴，不自动推断反应、命中间隔、资源随时间流失、技能冷却或效果到期。

## 运行与数据

```sh
python scripts/update_game_data.py --skip-enka --genshindb-ref 49a6544a6c6ae36089cb42fa591fc46f01de8bcf
python -m examples.skirk
python -m examples.skirk --constellation 6 --refinement 5 --print-buffs
```

示例比较强化普攻与普通爆发两个独立场景。默认不打印 buff，传入 `print_buffs=True` 才输出；所有计算仍返回 `buff_log`。示例中的三个天赋来源、三枚裂隙与各次触发资格是调用者声明的条件，不是程序自动推导的战斗事实。

名称与倍率取自固定版本 genshin-db。`tests/fixtures/skirk/provenance.json` 保存来源，数值总表夹具仅抽取相关角色/武器。数据更新会校验数组、装备规则和丝柯克的机制描述；描述变化时需要人工复核计算规则。

## 最小用法

```python
from gi_simulator import SkirkInputs, SkirkHitInputs, FavoniusInputs, TenacityInputs
from gi_simulator import (
    ActionRequest, HitContext, PartyMember, SkirkState,
    apply_action_result, artifacts_from_stats, calculate_action,
    load_character, load_weapon, make_followup_request,
)
from gi_simulator.skills.skirk import actions as skirk

request = ActionRequest(
    action=skirk.cast_skill(),
    party=[PartyMember(
        character=load_character('skirk'),
        constellation=0,
        weapon=load_weapon('苍耀', refinement=1),
        artifacts=artifacts_from_stats(
            main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
            substats={}, sets={'深廊终曲': 4},
        ),
    )],
    character_states={"skirk": SkirkState()},
)

result = calculate_action(request)  # 战技没有初始伤害；获得资源并开启苍耀窗口
request = apply_action_result(request, result)
request.action = skirk.cast_burst_extinction()
result = calculate_action(request)
request = apply_action_result(request, result)
request.action = skirk.cast_flash_normal_attack_1()
request.hit_contexts = [HitContext(character_inputs={"skirk": SkirkHitInputs(wither_ready=True)})]  # 明确确认本次满足 0.1 秒间隔
result = calculate_action(request, print_buffs=True)
```

`calculate_action` 不修改输入。`apply_action_result` 复制状态、应用新效果、带回爱可菲命座上下文，并清除本次专用的命中输入、裂隙事件和追击标记；它不会执行待处理追击。下一动作仍由调用者设置。

## 动作与层级

- `normal_attack_*` / `flash_normal_attack_*` 等函数返回单段 `Skill`，适合直接调用 `calculate_damage` 验证倍率。这一层没有资源、触发和队伍天赋的自动处理。
- `cast_normal_attack_1` 至 `cast_normal_attack_5` 是普通状态下的完整普攻；`cast_flash_normal_attack_*` 是七相一闪下的完整普攻。
- 普通重击为两段，强化重击为三段；普通第三段、强化第三和第四段为双段。`cast_*_hit_1`、`cast_*_hit_2` 和 `cast_*charged_attack_hit` 提供单段 action，允许穿插追击。
- 普通/强化下落攻击分别提供碰撞、低空落地、高空落地接口，碰撞不会自动合并到落地伤害。
- `cast_skill()` 点按进入七相一闪；`cast_hold_skill()` 长按进入移动状态并吸收已声明的附近裂隙。二者均不直接造成战技伤害。
- `absorb_rifts()` 用于长按移动期间再次吸收；强化重击命中、特殊爆发施放也会吸收当前裂隙。
- `end_stance()` 结束姿态。结束七相一闪时清除资源、凋尽和二命攻击窗口；结束长按移动保留资源。切出七相一闪之前必须显式结束姿态。
- `cast_burst()` 根据姿态选择爆发；也可用 `cast_burst_ruin()` / `cast_burst_extinction()` 明确选择。
- `record_rift()` 配合 `character_inputs={"skirk": SkirkInputs(rift_created=True)}` 记录已确认的反应事件与 2.5 秒触发间隔。队友 action 也可携带该标记，事件在其结算后记录，不计算反应附着过程。
- `receive_hit()` 配合 `incoming_damage` 处理六命受击分支；返回减伤后的数值和三次重击类追击，不改变角色生命值。

所有等级默认按基础天赋处理。丝柯克 C3 提升爆发，C5 提升战技；符合纯水冰且两种元素都存在的队伍条件时，战技额外 +1。`level_mode='final'` 表示已经包含这些加级，最高 15 级。七相一闪的普攻、重击、下落攻击读取战技倍率，伤害分类仍分别是普攻、重击、下落攻击。

## 状态与触发资格

`character_states[10000114]` 保存 `SkirkState`：

| 字段 | 含义 |
| --- | --- |
| `stance` | `normal`、`flash` 或 `hold` |
| `subtlety` | 当前蛇之狡谋，0–100；不等于元素能量 |
| `void_rifts` | 调用者确认当前可吸收的裂隙数，0–3 |
| `crossing_sources` | 有效死河渡断的队友英文键或 ID，例如 `["escoffier", "kaeya"]`；内部保存 ID，同来源只占一层 |
| `wither_remaining` / `wither_rifts` / `wither_level` | 凋尽剩余次数、施放时吸收数量、施放时最终爆发等级 |
| `c2_active` | 二命攻击窗口是否仍然有效 |
| `c6_stacks` | 当前有效六命层数，0–3 |

队友符合条件的水/冰命中会更新死河渡断来源。队伍里存在某角色不会自动产生该角色的层数。`state_events` 返回各次刷新、消耗和持续时间；调用者按每个来源/每次获得的层数管理独立到期。六命满层时新增层数应按新层替换旧层理解，不能把所有旧层持续时间一起刷新。

有凋尽的每次普攻命中必须提供 `HitContext.character_inputs[10000114].wither_ready`；可能触发六命的强化第三/第五段必须提供 `c6_ready`。`False` 表示此次不触发，`None` 表示未声明并会报错。每段的 `hit=False` 不消耗命中触发次数。提供 `hit_contexts` 时，其长度必须与主体伤害段数一致，并取代请求的整体 `hit`。

普通爆发施放即消耗资源，即使全部未命中。凋尽与六命命中触发则只在命中时消耗；六命普通爆发协同层数在施放时消费。

## 显式追击与顺序

`result.damages` 只包含本次已经结算的主体，`result.followups` 是尚未执行的追击描述。总伤害需要调用者合计主体与实际执行的追击，不能把描述当作已造成的伤害。

```python
request = apply_action_result(request, result)
for followup in result.followups:
    # 每次都使用最新回填的状态；此处资格必须由调用者按实际间隔决定。
    next_request = make_followup_request(request, followup, hit_context=HitContext(character_inputs={"skirk": SkirkHitInputs(wither_ready=False)}))
    hit = calculate_action(next_request)
    request = apply_action_result(request, hit)
```

特殊爆发触发的 C1 描述保存其是否可享受旧的 C2 窗口；本次新开的 C2 不会提前计入晶刃。这是结算阶段约束，不是角色属性锁面板。普通六命追击仍能按声明的间隔享受/消耗凋尽，追击不会递归生成同一种命座追击。

组合 action 按顺序完成主体各段，再返回追击；它不提供真实帧序。如果六命穿插在强化第三段两次命中之间且会影响凋尽消耗，必须用单段 action 分开调用，接口会拒绝有歧义的组合调用。其他需要精确交错队友命中、追击和 buff 变化的场景也应拆成单段，当前示例不是帧级实战复现。

## 装备条件

`equipment_states[角色ID]` 保存 `EquipmentState`，直接伤害/治疗接口也可传入装备状态快照。装备状态保存在 `EquipmentState.effects` 中，按注册键 `weapon:azurelight`、`artifact:finaleofthedeepgalleries`、`artifact:goldentroupe` 分组。通用配装、切人和到期操作见 [README](../README.md#7-装备条件切人与效果到期)。

- 苍耀是暴击率单手剑；合法单手剑角色都能装备。战技施放刷新 12 秒窗口，窗口内实时检查元素能量是否为零。通用自定义 `Skill` 若代表施放战技，在 action 请求上显式传 `cast_type='skill'`，不能仅凭 `damage_type='skill'` 推断施放事件。
- 深廊终曲二件套自动提供冰伤；四件套实时检查零能量和两个禁用标记。普攻造成正伤害后设置 `finale.burst_blocked=True`，爆发造成正伤害后设置 `finale.normal_blocked=True`，各返回六秒刷新事件。未命中、无伤害施放和重击不触发这两个禁用效果。
- 丝柯克的元素能量视为零，蛇之狡谋单独保存。其他角色需要显式填写当前 `energy`，未知值不会被当作零。能量变化后直接更新该字段；通用爆发的能量扣除与产球回能不在本版自动处理范围内。
- 调用者在窗口到期时清除 `azurelight.active`、对应的套装禁用标记，或角色层数。没有 `advance_time`，也不会自动执行计时器。
- 带状态的装备和角色增益由计算器生成，不要同时手动补入同名 `Buff`，否则会重复加成。

## 计算约定与来源

伤害基础区为：

```text
攻击力 ×（技能倍率 + 蛇之狡谋附加倍率）× 角色倍率修正
+ 外部附加基础伤害
```

凋尽属于普通增伤；万流归寂作用于适用技能自身倍率，不乘到爱可菲二命的附加基础伤害上。普通爆发额外蛇之狡谋倍率逐段加入，C2 只提升计入上限，不凭空提供额外资源。六命普攻/爆发追击分别采用对应天赋倍率，受击反击按重击处理。

- [固定版天赋](https://raw.githubusercontent.com/theBowja/genshin-db/49a6544a6c6ae36089cb42fa591fc46f01de8bcf/src/data/ChineseSimplified/talents/skirk.json)
- [固定版命座](https://raw.githubusercontent.com/theBowja/genshin-db/49a6544a6c6ae36089cb42fa591fc46f01de8bcf/src/data/ChineseSimplified/constellations/skirk.json)
- [固定版苍耀](https://raw.githubusercontent.com/theBowja/genshin-db/49a6544a6c6ae36089cb42fa591fc46f01de8bcf/src/data/ChineseSimplified/weapons/azurelight.json)
- [固定版深廊终曲](https://raw.githubusercontent.com/theBowja/genshin-db/49a6544a6c6ae36089cb42fa591fc46f01de8bcf/src/data/ChineseSimplified/artifacts/finaleofthedeepgalleries.json)
- [KQM 机制说明](https://keqingmains.com/q/skirk-quickguide/)
- [gcsim 爆发公式参考](https://github.com/genshinsim/gcsim/blob/master/internal/characters/skirk/burst.go)、[命座阶段参考](https://github.com/genshinsim/gcsim/blob/master/internal/characters/skirk/cons.go)

后两项用于补充机制核对，不作为倍率下载源，也不表示本项目已经复现其时间轴或全部帧序。伤害拆解会返回最终天赋等级、原技能倍率、资源附加倍率、角色倍率修正和外部附加值，便于逐段验证。


## 长按、裂隙与普通爆发示例

本节为独立场景；`advance()` 同时更新动作和事件输入，并携带计算结果。

```python
from gi_simulator import (ActionRequest, PartyMember, SkirkState, HitContext,
    calculate_action, apply_action_result, load_character, make_followup_request)
from gi_simulator.skills.skirk import actions as skirk

from gi_simulator import resolve_character_id
SKIRK_ID = resolve_character_id("skirk")

def advance(request, action, **changes):
    request = request.model_copy(deep=True, update={"action": action, **changes})
    result = calculate_action(request)
    return apply_action_result(request, result), result

hold = ActionRequest(action=skirk.cast_hold_skill(),
    party=[PartyMember(character=load_character("skirk"), constellation=6)],
    character_states={SKIRK_ID: SkirkState(void_rifts=1)})
hold, result = advance(hold, skirk.cast_hold_skill())
# 长按吸收产生的一命晶刃需要另外结算。
for followup in result.followups:
    followup_request = make_followup_request(hold, followup)
    hold = apply_action_result(hold, calculate_action(followup_request))
hold, _ = advance(hold, skirk.record_rift(), character_inputs={"skirk": SkirkInputs(rift_created=True)})
hold, absorption = advance(hold, skirk.absorb_rifts())
for followup in absorption.followups:
    followup_request = make_followup_request(hold, followup)
    hold = apply_action_result(hold, calculate_action(followup_request))
hold, _ = advance(hold, skirk.end_stance())
hold, burst = advance(hold, skirk.cast_burst_ruin())
print(len(burst.damages), len(burst.followups))
# 六命普通爆发追击同样逐项执行。
for followup in burst.followups:
    followup_request = make_followup_request(hold, followup)
    hold = apply_action_result(hold, calculate_action(followup_request))
```

普通爆发要求非七相一闪姿态且至少 50 点蛇之狡谋；额外资源倍率由实际资源决定。`cast_burst_extinction()` 则要求七相一闪且资源大于零，建立凋尽窗口，不直接生成主体伤害。

## 六命受击与命座使用对照

```python
counter = ActionRequest(action=skirk.receive_hit(),
    party=[PartyMember(character=load_character("skirk"), constellation=6)],
    character_states={SKIRK_ID: SkirkState(stance="flash", subtlety=45, c6_stacks=1)},
    incoming_damage=1000)
result = calculate_action(counter)
print(result.incoming_damage_after_reduction)  # 200
counter = apply_action_result(counter, result)
for followup in result.followups:
    followup_request = make_followup_request(counter, followup)
    counter = apply_action_result(counter, calculate_action(followup_request))
```

`incoming_damage` 是待应用六命减伤的输入值，不经过敌方攻击公式，也不直接扣 `health_states`。若同时模拟实际血量，需要调用方使用通用生命值接口注入减伤后的伤害，不能同时重复扣除原始伤害。

| 命座 | 如何使用 |
| --- | --- |
| C1 | 吸收裂隙后读取并执行 `result.followups` 的晶刃 |
| C2 | 战技额外资源自动获得；特殊爆发开启攻击窗口；普通爆发的额外资源计入上限自动提高 |
| C3/C5 | 爆发/战技基础等级分别 +3；最终等级使用 `level_mode="final"` |
| C4 | `crossing_sources` 有效时自动计算攻击力加成，无需另添 Buff |
| C6 | 吸收叠层；强化第三/第五段通过 `HitContext(character_inputs={10000114: SkirkHitInputs(c6_ready=...)})` 确认触发；普通爆发或 `receive_hit()` 消耗对应层数并返回追击 |

### 到期与资源更新

下面是状态操作示意，须在调用方确认相应时间或资源变化后执行：

```python
state = counter.character_states[SKIRK_ID]
state.subtlety = 30  # 调用方确认的当前资源，不是自动按时间扣减
state.c2_active = False
state.wither_remaining = 0
state.crossing_sources.clear()  # 示例假定所有来源均已到期；单个来源到期只删除对应 ID
state.c6_stacks = 0  # 示例假定所有层已到期；逐层到期时只减少对应层数
counter, _ = advance(counter, skirk.end_stance())
```

六命来源与天赋来源的到期时间由调用者保存，不能因一次新触发而刷新全部旧层。装备到期见 README；角色状态和装备状态互相独立。
