# 元素附着与反应引擎

规则版本：`2026-11-15`。运行时不下载规则，也不更新整套角色数据。适用范围为 **60 FPS、单敌人、对敌附着、无空间与卡肉**；角色自身附着只记录、供以角色为中心的元素转化判定读取（`ctx.apply_self_aura`，如鼓舞领域的火元素），不与敌人身上的元素反应；风元素可对自身附着触发自身扩散（`ctx.self_swirl`，如蒲公英领域，gcsim `ReactWithSelf`）：按 gcsim 的消耗量换算扩散耐久，5 帧后对敌人造成扩散伤害并附着；环境附着、多目标传播与自伤扣血不在本版范围内。护盾的登记、受击吸收与击破见 [BATTLE.md](BATTLE.md) 的「护盾」一节。

## 支持范围与入口

支持七元素输入，火水雷冰草保存附着量；风、岩作为触发元素。支持蒸发、融化、冻结、碎冰、超载、感电、超导、扩散、结晶、燃烧、绽放、超绽放、烈绽放、原激化、超激化、蔓激化，以及月感电、月绽放、月结晶、星超导、星扩散。

`simulate_battle()` 自动维护状态；`calculate_damage()`、`calculate_action()` 仍是单次计算，不会自动模拟敌人附着。后两者的 `reaction` 接受蒸发、融化、超激化、蔓激化。独立反应伤害使用 `ReactionDamageRequest` / `calculate_reaction_damage()`，直接月/星伤害可标记在 `Skill.reaction_damage` 上。

月绽放触发生成草原核与草露，不立即产生月绽放伤害；星超导触发产生领域，不立即产生星超导伤害。后两类直接伤害由角色能力或显式 `Skill` 输入提供。不会从角色元素或队伍月兆等级推断开启能力。

```python
from gi_simulator import ReactionContext, Reaction, Skill

context = ReactionContext(
    enabled_variants={Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM},
    moonsign_level=2,             # 与 enabled_variants 分开
    moonsign_members={'furina'},  # 仅用于演示显式假设，非角色实际月兆身份
    verdant_dew=1,
)
direct = Skill(name='自定义直接月绽放', multiplier=300, scaling_stat='elemental_mastery',
               element='dendro', reaction_damage='lunar_bloom', verdant_dew_cost=1)
```

`BattleRequest.reaction_context` 和简化配置的 `team.json.reaction_context` 都接受此结构。显式提供能力、身份、资源会进入 `assumptions`；不会据此实现未注册角色的整套技能。`radiance` 可按角色 ID 声明允许的星辉映类型，未指定成员按有效范围内处理，空集合表示不进入辉映。

## 代码职责与复用

| 入口 | 职责 |
|---|---|
| `data/reaction_rules.py` | 反应类别、事件元素校验、替代关系、优先级、消耗系数、伤害与生成限频、生命周期常量 |
| `battle/timing.py::merge_timings/resolve_timing` | 复用分层及逐段配置，`None` 继承、显式零覆盖 |
| `battle/gauges.py::Aura` | 纯状态转移；普通附着、冻结层、原激化、燃烧层与燃料；来源各自的剩余元素量 |
| `battle/aura.py::ElementalSystem` | 附着 ICD、`prepare/commit/settle`、有序反应链、草原核独立命中 ICD、二次附着 |
| `battle/reaction_effects.py::ReactionEffects` | 复用 `Battle.schedule/version/ready/gate` 管理持续反应、造物、资源和辉映 |
| `engine/reactions.py` | 增幅、加算、剧变、月/星、结晶护盾公式；等级基数的唯一来源；多人排序与抽样 |
| `engine/reaction_runtime.py` | 复用 `resolve_member_snapshot` 读取属性；结算前 Hook 在副本执行，成功后只提交一次 |
| `engine/damage.py` | 普通命中公式；共享抗性与暴击函数；激化加算进入技能基础伤害 |
| `Battle.add_damage` | 一次入账总伤害，按加权贡献拆分角色统计 |

没有新建第二套面板、调度器、装备注册系统或事件总线。持续反应不会被包装成角色施放技能，因此不自动产球，也不经过普通技能命中 Hook。

## 附着、共存和顺序

- 普通附着使用 `0.8 × 输入 U` 的留存量和原衰减规则。每个来源分别记录余量；消耗与自然衰减同时推进来源记录，过期来源不再参加多人伤害。
- 冻结层独立于底层水冰。冻结只保留原附着的剩余量：触发元素超出消耗的部分不留作附着（KQM Evidence「Simultaneous Hydro/Frozen Application」，gcsim 同），例如 1U 冰上施加 2U 水只得到冻结，2U 水上施加 1U 冰则冻结并保留水。钝击先碎冰，再按剩余底层附着解析元素反应；零附着或被 ICD 阻止的钝击仍可碎冰。火对冻结的融化同时消耗冰与冻结层；雷对冻结按冰层、冻结层处理。
- 原激化单独衰减，雷/草命中可产生加算反应；水与火按草性质作用于它。水同时碰到原激化和草只产生一次绽放；草攻击水雷共存状态可由新原激化再次触发绽放。
- 反应顺序读取显式表，与元素字典插入顺序无关。一次输入可以产生多项反应，例如超载后蒸发、冻结后绽放。
- `prepare()` 使用副本，不消耗实时元素量或 ICD。`commit()` 在施法者侧输入取定之后、读取敌人减抗减防计算伤害之前提交附着/ICD并按序发布反应事件（gcsim 先 `React` 再 `calc`，事件施加的减抗减防作用于触发的这一击，进攻属性增益从下一击起）；伤害之后 `settle()` 记录反应并结算剧变伤害等后果。同帧下一次命中读取最新状态。
- 反应后置增益不回溯修改已入账伤害。二次冰附着、燃烧火附着仍经同一个解析器。

附着输入继续使用 `ActionTiming` / `AttachmentConfig`。`icd_sequence` 是一个计时窗口内的**有限附着量乘数序列**，如 `[1, 0, 0, 2]`；序列结束后等待时间窗口重置。默认标准序列是 `[1,0,0] × 8`，150 帧重置。指定 `icd_hits` 则使用对应的循环命中间隔。直接月/星伤害默认零附着，不继承动作级 `aura_units`，只有逐段配置写明的元素量才生效。

计数触发不重置计时起点；时间触发同时重置计数。`0/30/60/90/150` 帧的标准输入在 `0/90/150` 帧附着。不同角色、共用组、敌人与各草原核独立记账。未命中、零附着不推进附着 ICD；`hits_cores=False` 可声明攻击不命中草原核。

## 伤害与属性时机

记等级基数为 `L`、精通为 `EM`、专属反应加成为 `B`。

| 类型 | 基础部分 | 后续乘区 |
|---|---|---|
| 增幅 | 复用 `amplifying_multiplier` | 作用于普通命中 |
| 激化加算 | `L × 系数 × (1 + 5EM/(1200+EM) + B)` | 与角色附加基础相加，再用普通增伤、防御、抗性、暴击 |
| 剧变 | `L × 系数 × (1 + 16EM/(2000+EM) + B)` | 抗性；默认无普通增伤、防御、暴击 |
| 月/星 | 独立反应使用 `L`，直接伤害使用技能缩放值；精通区为 `6EM/(2000+EM)` | 专属基础提升、反应加成、附加基础、擢升、抗性和暴击分别计算 |

月反应的系数在附加基础之前；星伤害的反应系数还乘附加基础。直接星扩散系数为 1，间接初始风伤为 0.75，冰爆炸为 2/3。直接星超导系数由当前领域增益确定。普通伤害加成和防御区不进入月/星公式。需要融化的星扩散二次冰伤按参与者精通分别计算增幅。

`ReactionModifier` 的 `reactions/origins/elements` 为空时不限制范围。`damage_bonus`、`base_damage_bonus`、`crit_rate`、`crit_damage`、`elevation` 用百分数输入，`additive_base_damage` 用绝对值。`fixed_crit_rate/fixed_crit_damage` 支持剧变固定暴击接口：固定暴击率相加，固定暴伤取最大值，再叠加普通修正。不会默认继承角色暴击。

贡献者只来自实际有效附着或造物积累的贡献记录。间接月感电、月结晶、星扩散按贡献伤害排序，权重为 `0.6/0.3/0.05/0.05`，缺人不重新归一化。期望值枚举至多 16 种暴击组合；实际伤害用战斗 RNG，按暴击后数值重新排序。伤害颜色标记取最高贡献的暴击结果。角色归属合计等于总伤害，每次命中只增加一次总额。

感电与燃烧在触发/刷新时保存角色进攻属性，目标抗性在伤害发生时读取；感电所有权由最后一次有效触发更新（首跳用触发时的所有权与属性）。草原核保存生成者，爆炸读取生成者当前属性；超/烈绽放读取转化者属性。月感电、月结晶、星扩散动态读取各贡献者属性。

## 持续反应与造物

| 机制 | 本版固定规则 |
|---|---|
| 感电 | 新感电的首跳在触发后 10 帧，之后从触发起第 70 帧开始每 60 帧一跳，跳伤时水雷不共存则感电结束；进行中被刷新只更新所有权与属性，不额外跳伤，也不重置节奏；每跳造成伤害时水雷仍共存，则 6 帧后水雷各消耗 0.4U；水或雷耗尽（反应消耗、跳伤消耗或自然衰减）即结束，之后的触发是新感电；同一来源 30 帧内至多一次感电伤害；以上按 gcsim `TryAddEC` |
| 燃烧 | 独立 2U 层和燃料；15 帧周期，跳过第九次周期；初次有效伤害与之后每 120 帧可施加 1U 火；草元素附着以 0.8 倍附着量覆盖燃料（可以变少），燃烧进行中的火元素附着不改变燃料（gcsim `TryBurning`）；燃料耗尽结束，此后（包括尚未到下一跳的同一周期内）重新触发的燃烧从新起点计时，第九次周期也重新计数（gcsim `burningTickSrc`） |
| 草原核 | 绽放后 30 帧生成（生成前不能被转化，也不计入上限）；最多 5 个，生成后 300 帧消失、再 1 帧爆炸（反应后共 331 帧）；第六个生成时最早的核心消失，1 帧后爆炸；烈绽放在命中后 1 帧、超绽放在命中后 60 帧造成伤害，读取结算时的面板；转化后旧到期任务失效；各伤害类型每来源 30 帧最多两次；以上按 gcsim |
| 超导 | `AppliedEffect` 物理减抗 40%，720 帧；不和星超导物理减抗叠加 |
| 结晶 | 普通结晶 60 帧全局门控，包括元素量消耗；23 帧后生成晶片（冻结视为冰），护盾值按生成时的等级/精通锁定；生成 31 帧后可拾取，存在 900 帧，至多 3 枚（超出时最早的消失）；拾取后场上角色获得 906 帧结晶护盾（`ShieldEvent`，`shield_type='crystallize'`）；以上按 gcsim。拾取由 `pick_up_crystallize` 指令、`auto_crystallize_pickup` 或角色适配器（`ctx.pick_up_crystallize()`）触发 |
| 月感电 | 雷云 330 帧，触发刷新寿命；初次检查 9 帧，之后每 6 帧检查水雷；雷击后 2 秒（到期当帧仍算在内，与 gcsim 相同）内不再雷击，实际间隔 126 帧；消耗各 0.4U |
| 月绽放 | 普通核心加草露；每次有效生成排入 150 帧填充队列；库存及待填充合计最多 3 |
| 月结晶 | 仅替代水结晶，无普通结晶门控；三个有效触发产生一次三段谐奏，23/35/47 帧命中；月笼 540 帧，谐奏刷新寿命与清空本轮贡献者；月笼存在期间 `ActionRequest.moondrift` 为真（坚定之岩、计数岩元素创造物的效果读取） |
| 星超导 | 领域 360 帧，可刷新；每 240 帧读取并清空有效冰雷附着计数，最多 12，同角色计数冷却 6 帧（gcsim 状态到期当帧仍有效，实际间隔 7 帧）；首个创建领域的命中不计数 |
| 星扩散 | 冰扩散才替代；风旋 181 帧自动引爆，第三次触发提升等级，第六次提前引爆；初始风伤无附着，爆炸 1U 冰；辉映 480 帧 |

超载、超导、扩散的生成间隔为 6 帧，碎冰为 12 帧；与各自的伤害限频分开。超载每来源每 30 帧一次，超导/碎冰/各元素扩散每来源每 30 帧两次。附着与反应通知不因伤害限频而消失。

星超导每轮记录 `n=0` 时伤害系数 1、冰雷增伤 20%；`n>0` 时系数 `1.4+0.05n`、冰雷增伤 `28%+n%`，物理减抗 40%。辉映独立记录，星超导优先。月兆二级的非月兆角色施放战技/爆发会按现有面板施加最长 20 秒、最高 36% 的月反应增益，后施放者覆盖前者；数值每 60 帧按施放者当前面板刷新（持续时间不变），任何角色（含月兆角色）再施放战技/爆发时停止刷新、保留当时的数值（gcsim setupAscendantGleam 同）。

单目标模型不生成扩散对原目标之外的传播或额外命中。草原核的生成、爆炸、烈绽放与超绽放按上表的固定延迟结算，转化在命中当帧发生；不模拟核心的落点、飞行路线和距离。月笼、雷云、风旋按表中帧规则调度；范围视为有效。这些是仿真时序约定，不代表客户端每种命中的网络/动画延迟。

## 角色与装备接入

`CharacterHooks` 增加可选接口：

- `reaction_capabilities(request) -> list[ReactionContext]`：返回开启能力、月兆身份和辉映资格；沿用角色注册表。
- `prepare_reaction_damage(request_copy, damage_request, effects)`：在副本上修改贡献者的 `modifiers`，描述消耗与效果。预览和期望枚举不会重复消耗，成功结算只提交一次。
- `on_reaction_damage(request, event, effects)`：专用伤害结算后通知，独立反应不再经过普通技能 `after_hit/on_party_damage`。
- `on_reaction_state(request, event, effects)`：风旋创建/引爆、进入辉映、月笼生成（`moondrift_created`，无月笼时的月结晶形成新的月笼，gcsim 一次生成 3 个岩元素创造物；如叶洛亚的夜莺之歌）、月笼谐奏（`moondrift_harmony`，在谐奏攻击排入之前，gcsim OnMoondriftHarmony；如兹白突破一）通知；允许调整 `duration_frames`。
- `bloom_core_lifetime(request, owner) -> int | None`：绽放（含月绽放的核心）改为生成丰穰之核时返回其寿命帧数（全队取最短）。丰穰之核不能触发超绽放与烈绽放，伤害请求带 `variant='bountiful'`（如妮露突破一）。
- 诳言之核（奈芙尔突破一）不是钩子，由角色在按帧战斗里调用 `BattleContext.deceive_dendro_cores(帧数)`：现有草原核（含丰穰之核）转为诳言之核，此后窗口内触发的月绽放（按触发帧判断）改为生成诳言之核。诳言之核不能触发超绽放与烈绽放，到期或被挤掉时不迸发；`absorb_seeds_of_deceit(limit)` 吸收，`dendro_cores()` 读取现有核心。
- 草原核提前迸发（卡维）由角色调用 `BattleContext.rupture_dendro_cores()`：现有草原核下一帧消失、再过 1 帧造成绽放伤害（gcsim 把剩余寿命改为 1 帧），返回数量；丰穰之核与诳言之核不受影响。
- `verdant_dew_speed(request) -> float | None`：草露获取速度提升（0.25 即生成间隔 150 帧 ÷ 1.25 = 120 帧），全队取最大（如奈芙尔四命）。
- 极星辉域不是钩子：角色可在按帧战斗里调用 `BattleContext.start_polestar_field()`，以自己为来源创建或刷新领域，效果与星超导触发相同（如米提亚创造递变信标）。
- `reaction_extra_hit(request, reaction) -> float`：雷暴云雷击（36 帧后、不消耗元素量）与月笼谐奏（同帧）每次攻击的额外一次概率，取全队最大值，用战斗 RNG 抽取（如哥伦比娅突破四）。
- `statuses(request)` 返回 `CombatStatus(key='nightsoul_blessing', target_id=角色)` 时，按帧战斗中该角色触发的 `ReactionEvent` 带 `nightsoul_blessing=True`（如茜特菈莉的伊兹帕帕存在期间）。
- 燃烧已在进行中（命中前仍有燃烧与燃料）时再次触发的燃烧，以及燃烧自身的火元素附着，产生的 `ReactionEvent` 带 `ongoing=True`。gcsim 只在燃烧开始时发出 OnBurning，此后不再发出任何反应事件，因此按触发反应生效的效果（包括监听全部反应的效果）都应忽略这类事件：山王长牙、艾梅莉埃一命、蔓生之草、烬城勇者绘卷、饰金之梦、苍古自由之誓、纳西妲灭净三业均如此。
- 每段命中的 `HitContext.enemy_auras` 记录本次命中反应**前**的敌人状态（元素名及 `frozen`/`quicken`/`burning`），供增伤、暴击等伤害条件读取（如冰风迷途的勇士、匣里龙吟、粉碎之冰；gcsim 的 `ApplyAttackMods` 先于 `React`），装备在 `EquipmentEffect.hit_buffs()` 中使用。`auras_after_hit`（按帧战斗写入 `enemy_auras_after`，未提供时等于 `enemy_auras`）是本次反应与附着**后**的状态，供命中后触发的效果读取（如雪葬的星银、柔灯挽歌、刻晴二命、平藏聚风真眼；gcsim 的 `OnEnemyDamage` 与攻击回调）。两者按帧战斗自动填写，显式接口由调用方提供，`None` 表示未知。
- 直接月/星伤害（`Skill.reaction_damage`）的基础伤害同样乘以命中阶段的 `HitResolution.talent_multiplier`（如奥黛塔突破四）。

装备复用 `EquipmentEffect.prepare_reaction_damage`（返回来源 ID 到修正列表的映射）和 `on_reaction_damage`。普通反应通知继续使用 `dispatch_events` 与 `ReactionEvent`。新变体是否兼容原反应由监听方明确判断，不默认向所有监听器额外发送原反应。

时间适配器可通过 `BattleContext.reaction_context`、`radiance`、`thundercloud` 取得独立快照，用 `consume_verdant_dew()` 消耗草露（先消耗草露、再消耗山月草露；`reaction_context.dew` 为两者合计），用 `add_moonridge_dew()` 发放山月草露（至多 3 枚）。普通 `Skill` 也可用 `verdant_dew_cost` 声明消耗；资源不足在该次伤害前报错。未实现的角色可先用显式配置与自定义 Skill 验证引擎，再接入完整角色注册。

沃雅妮莎沿用 `consume/create_vortex/detonate_vortex/extend_radiance`。自动伤害与旧报告共享 `stellar_modifier`，每次多人伤害各适用领唱/重唱池只扣一次。真实风旋的计数与定时器只有引擎一份；角色仅保存形态及余辉。她不自行开启星反应；只延长星扩散辉映。丝柯克增加星超导裂隙条件，仍走原 150 帧门控。烬城勇者绘卷沿用反应元素通知，碎冰不触发元素增伤。

手工 `ReactionEvent` 仍然只是通知；旧 `StellarDamageEvent` 仍然只输出修正报告，即使同时启用自动系统也不直接入账伤害。

## 输出、兼容与验收

- 旧 `total_damage/damage_by_character/damage_by_skill` 保留；多人结果通过 `attribution` 分摊。
- `reaction/aura/reaction_construct/radiance` 日志提供有序过程；伤害日志包含每位贡献者、修正、期望/实际伤害和规则版本。
- `log_mode="attacks"` 只保留实际对敌伤害，仍包含感电、燃烧、核心与月/星伤害；`full` 保留完整过程，`none` 关闭日志。省略该字段时兼容 `detailed_log`。`BattleResult.format_attacks()` 和运行配置的 `text` 文件提供同一批攻击的可读视图。
- 每位反应贡献者的 `buff_usages` 保留实际使用的精通、缩放属性、暴击、抗性及专属修正来源。普通剧变不显示未使用的普通增伤、防御或暴击；固定暴击覆盖及反应选择器按实际公式筛选。感电/燃烧保留触发或刷新时的进攻来源，动态抗性使用当前来源。多人伤害总额仅记录一次，Buff 按贡献者展示，格式化不再次消耗沃雅妮莎次数或抽取随机数。
- `reaction_outputs` 在关闭详细日志时仍保存晶片护盾（`crystallize_shard`，拾取为 `crystallize_pickup`）、潜在自伤和草露结果。自伤是应用目标抗性/护盾前的潜在值，不扣角色血量，不增加对敌总伤害。
- `final_state.reactions` 提供最终附着、状态、构造物、资源和辉映。它是诊断快照，不是恢复队列的存档。
- 新输入字段有默认值；BattleRequest 和 ReactionDamageRequest 的 JSON 输出转换回构造输入单位。ICD 修复、火打冻结和新增附着可改变旧战斗结果，零附着输入仍可关闭自动附着。

可执行示例：`python -m examples.reactions --case ordinary|dendro|lunar|stellar`，不传参数执行四组。示例使用已有角色作为属性来源、自定义元素攻击演示规则，不宣称这些角色拥有示例技能。

测试位于 `tests/test_reaction_damage.py`、`tests/test_reaction_engine.py`、原有 `test_battle_elements.py` 等。包含独立数值、暴击后重排、ICD 边界、共存顺序、自然到期/刷新、核心上限与转化、二次反应、角色次数、旧事件、配置与结果往返、日志开关与种子确定性。
