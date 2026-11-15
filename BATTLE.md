# 用户编排与按帧战斗

使用 Python 3.12。用户填写动作，`simulate_battle()` 按顺序执行；`validate_battle()` 在独立状态副本上运行相同的调度流程，返回错误列表。注册、Hook 和原有同步计算接口继续保留。

## 直接运行与配置文件

在 IDE 中选择已安装项目依赖的 Python 3.12 或更高版本解释器，打开 `scripts/run_battle.py` 并点击运行。脚本根据自身位置定位仓库，自动读取 `examples/battle.run.json`，支持从任意工作目录启动。

| 文件 | 用户填写的内容 |
| --- | --- |
| `examples/battle.run.json` | 队伍文件 `team`、手法文件 `sequence`、结果文件 `output`、明细文件 `csv`、`seed`、`detailed_log`、`validate_only` |
| `examples/battle.team.json` | `party` 中的角色、命座、武器、圣遗物、`talents`，以及敌人、开场前台和初始状态 |
| `examples/battle.json` | 角色动作顺序、重复次数和主动等待秒数 |

运行配置里的相对路径以运行配置文件所在目录为基准。默认输出到 `.cache/battle/result.json` 和 `.cache/battle/events.csv`，父目录自动创建。`output`、`csv` 可以省略或填 `null`。`validate_only: true` 会在独立状态上运行同一调度流程并打印校验结果，输出文件只在正常运行模式下写入。输出路径必须与输入文件及其他输出路径不同。

`seed` 默认 0，`detailed_log` 默认 `true`。关闭明细仍保留总伤害和统计，CSV 仅有表头。运行配置还支持 `max_frames`（默认 216000）和 `max_events`（默认 200000）上限。脚本成功返回 0，战斗中止返回 1，配置或文件错误返回 2。

队伍配置中每名角色可添加 `"talents": {"normal": 8, "skill": 9, "burst": 10}`。三类等级省略时均为 10，采用基础天赋等级，命座加级由已有机制处理。普攻、重击和下落共用 `normal`。角色等级、命座、武器精炼及圣遗物输入沿用 [README 配装说明](README.md#2-选择角色武器和圣遗物)。队伍顶层支持 `active_index`、`enemy`、`freeze_immune`、`attack_speed`、`health_states`、`character_states`、`equipment_states`。默认第一名角色在前台、敌人90级且抗性10%、全队满血和满普通能量。

手法只需按顺序填写动作，例如下面的两轮流程。

```json
{
  "rotations": [{
    "name": "双人示例",
    "repeat": 2,
    "steps": [
      {"actor": "furina", "actions": ["skill", "burst"]},
      {"actor": "skirk", "actions": ["skill", "burst"]},
      {"repeat": 5, "steps": [
        {"actor": "skirk", "actions": ["normal", "normal", "dash"]}
      ]},
      {"wait_seconds": 27}
    ]
  }]
}
```

`actor` 使用角色英文键或 ID，并须属于队伍。`skill`、`burst`、`normal`、`charged_attack`、`dash`、`jump` 分别表示战技、爆发、自动普攻段、重击、冲刺、跳跃；已实现的动作也支持显式普攻段、长按战技及下落。角色切换由模拟器插入，采用内置切人耗时和前一个动作的切人衔接帧。同角色连续动作直接衔接，跨重复和跨轮次连续追踪前台。

`wait_seconds` 按60帧/秒向上取整。冷却、能量或特殊资源不足会停止，结果保留已执行内容，错误和日志路径指向原手法文件中的轮次、重复次数及动作索引（从0开始）。最后一条指令完成时结束模拟，需要继续观察后台效果时在末尾添加等待。

动作帧、冷却、产球、后台周期和默认切人耗时由维护者在 `src/gi_simulator/data/battle_timings.json` 中管理。JSON 的 `actions` 按 `角色键.动作键` 保存时序，`periods` 保存后台效果的首次延迟和间隔，`default_swap_frames` 保存切人耗时，`fps` 固定为60。每条时序保留 `provisional` 暂定值标记。`default.dash`、`default.jump` 提供通用动作，`skirk.dash` 和 `furina.skill_pneuma` 提供专属时序。数据随 Python 包发布。`battle/timing.py` 统一负责按需加载、模型校验、缓存、选择时序和合并覆盖值；导入包时不读取帧表，首次实际使用时才加载。修改数据后建议重启模拟进程；开发和测试中也可调用 `load_battle_timings.cache_clear()`，让后续查询重新加载，但不会修改已构造的命令或已排定的事件。相关状态适配沿用角色机制。新手法文件只接受编排字段。示例两次普攻加冲刺的时长由实际动作衔接决定。

`examples/battle.json` 使用下列队伍与两轮手法，`examples/battle.py` 默认直接读取这三份配置，不覆盖命座。所有武器均为90级，天赋基础等级均为10，命座及队伍天赋加成由机制计算。每人使用30条平均档副词条，具体条数保存在配装的 `roll_counts` 中。

| 角色 | 等级／命座 | 武器 | 四件套 | 沙／杯／冠 | 30条副词条分配 |
|---|---|---|---|---|---|
| 芙宁娜 | 90／2命 | 精5西风剑 | 烬城勇者绘卷 | 充能／生命／暴击 | 生命6、暴击8、暴伤8、充能8 |
| 爱可菲 | 100／6命 | 精5香韵奏者 | 黄金剧团 | 攻击／冰伤／暴伤 | 攻击2、暴击8、暴伤5、充能15 |
| 沃雅妮莎 | 90／0命 | 精5讨龙英杰谭 | 千岩牢固 | 生命／生命／生命 | 生命百分比10、固定生命20 |
| 丝柯克 | 90／0命 | 精1苍耀 | 深廊终曲 | 攻击／冰伤／暴伤 | 攻击8、暴击10、暴伤12 |

每轮顺序：芙宁娜 E Q → 爱可菲 E Q → 沃雅妮莎 E → 丝柯克 E、五段普攻、Q、五段普攻、重击、五段普攻、闪避、五段普攻。这里的五段普攻是连续5次 `normal`，由姿态自动映射强化动作。每轮结束后显式等待4秒，再进入下一轮；第二轮也保留这一完整轮次的末尾等待。初始能量沿用默认满能量，循环中不补充外部能量或重置冷却。配装按默认种子0验证可完成两轮，未进行配装最优化。

程序内可使用 `load_battle_config(path)` 得到 `BattleRequest`，或使用 `run_battle_config(path)` 加载、运行和输出。后者返回 `BattleResult`；仅校验模式也返回独立试运行的结果。配置和文件错误抛出异常，战斗中的动作失败保存在 `BattleResult.error` 和 `error_path`。`error_path` 仅用于内存中的诊断和终端报错，不写入结果文件。

## 圣遗物输入方式

`party` 中每名角色的 `artifacts` 可选择以下三种格式。不同角色可使用不同模式；同一个配装只使用一种。百分比按百分数填写，例如 `crit_rate: 33.05` 表示增加33.05个百分点。套装统一在 `sets` 中指定，效果由模拟器加入。

这些配装字典也可直接传给 Python 的 `build_artifacts()`；JSON 和各 `artifacts_from_*()` 便捷函数共用输入转换、属性校验与套装处理。

逐件录入：每件填写部位、实际主词条值和副词条，默认五星20级；其他星级或等级显式填写 `rarity`、`level`。支持1至5件，不需要另填副词条总量。

```json
{
  "mode": "pieces",
  "pieces": [
    {"slot": "flower", "main_stat": "flat_hp", "main_value": 4780,
     "substats": {"crit_rate": 10.5, "crit_damage": 21}},
    {"slot": "feather", "main_stat": "flat_attack", "main_value": 311,
     "substats": {"attack_percent": 10.5, "crit_damage": 21}},
    {"slot": "sands", "main_stat": "attack_percent", "main_value": 46.6,
     "substats": {"crit_rate": 10.5, "crit_damage": 21}},
    {"slot": "goblet", "main_stat": "cryo_damage_bonus", "main_value": 46.6,
     "substats": {"attack_percent": 10.5, "crit_rate": 7}},
    {"slot": "circlet", "main_stat": "crit_damage", "main_value": 62.2,
     "substats": {"attack_percent": 10.5, "crit_rate": 10.5}}
  ],
  "sets": {"goldentroupe": 4}
}
```

自动分配词条：指定沙、杯、冠主词条、有效副词条种类和总条数，可选权重；省略权重的属性按1计算。花、羽主词条自动添加，均按五星满级。这是按平均档数值分配理论词条，不进行伤害最优化或单件强化模拟。

```json
{
  "mode": "rolls",
  "main_stats": {"sands": "attack_percent", "goblet": "cryo_damage_bonus", "circlet": "crit_damage"},
  "effective_stats": ["attack_percent", "crit_rate", "crit_damage"],
  "total_rolls": 30,
  "weights": {"crit_damage": 2},
  "sets": {"goldentroupe": 4}
}
```

总属性录入：填写五件圣遗物主副词条的合计，包含花、羽主词条；不含角色、武器、套装效果及其他 Buff。不会额外补主词条，不能同时填写 `pieces`、`substats` 或 `roll_counts`。

```json
{
  "mode": "totals",
  "total_stats": {
    "flat_hp": 4780,
    "flat_attack": 311,
    "attack_percent": 96.15,
    "cryo_damage_bonus": 46.6,
    "crit_rate": 33.05,
    "crit_damage": 128.25
  },
  "sets": {"goldentroupe": 4}
}
```

也兼容原有的“主词条＋副词条汇总”写法：`{"mode": "manual", "main_stats": {"sands": "attack_percent", "goblet": "cryo_damage_bonus", "circlet": "crit_damage"}, "substats": {"crit_rate": 30}, "sets": {"goldentroupe": 4}}`，其中 `substats` 不含主词条。原有 `ArtifactBuild.model_dump()` 展开的配装 JSON 仍可加载。

若输入的是“圣遗物使攻击增加1197”这种已经换算的面板贡献，先用 Python 的 `artifacts_from_contributions(character=..., weapon=..., main_stats=..., contributions=...)` 转换，再将返回值的 `model_dump()` 放入 `artifacts`。转换结果只适用于对应角色基础属性与武器，完整用法见 [README](README.md#从圣遗物面板贡献转换)。

## 底层 Python 接口

底层接口支持直接构造 `BattleRequest`，或通过 `BattleRequest.model_validate_json()` 加载完整战斗请求后传给 `simulate_battle()`。当前 `examples/battle.json` 使用简洁手法格式，由新配置入口加载。日常运行入口为 `scripts/run_battle.py`。

```python
from gi_simulator import (
    BattleRequest, Rotation, ActionCommand, ActionTiming, Combo,
    Repeat, Wait, Swap, simulate_battle, validate_battle,
)

request = BattleRequest(
    party=[{"character": "skirk", "constellation": 0}],
    combos={
        "n2d": Combo(name="n2d", steps=[
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="dash"),
        ], total_frames=90),
    },
    rotations=[Rotation(steps=[
        ActionCommand(action="skill"),
        ActionCommand(action="burst"),
        Repeat(count=3, steps=[Combo(name="n2d")]),
        Wait(frames=120),
    ])],
)
assert not validate_battle(request)
result = simulate_battle(request)
print(result.completed, result.total_damage, result.dps)
```

动作的 `actor` 默认当前前台；指定其他角色时必须先 `Swap(actor="角色键")`。`normal` 自动选择当前普攻段，`normal_attack_1` 等显式指定段数。冲刺、跳跃、技能、爆发和切人会重置普攻序列；连续普攻间隔达到 90 帧也会重置。丝柯克在七相一闪中自动将普通动作映射至强化动作，切人自动结束姿态。后台事件不会重置前台普攻段数。

## 自定义时序

统一 60 帧/秒。非整数后台周期按 `ceil(起点 + 首次延迟 + n × 间隔)` 计算。一次动作中有多少个伤害段，就必须有多少个 `hit_frames`；不通过修改帧表增加或删除伤害段。

优先级为：动作或连段实例覆盖 → 连段模板覆盖 → 所选时序方案 → 内置帧表。`None` 表示继承，0 是有效覆盖值。`transition_frames` 按后续动作类别逐项合并；其余字段整体覆盖。

```python
request.timing_profiles = {
    "measured": {
        "skirk.flash_normal_attack_1": ActionTiming(
            hit_frames=[12], transition_frames={"normal": 15}
        ),
        "skirk.flash_normal_attack_2": ActionTiming(
            hit_frames=[11], transition_frames={"dash": 14}
        ),
    }
}
request.profile = "measured"
request.rotations[0].steps[2] = Combo(
    name="n2d",
    total_frames=100,
    overrides={1: ActionTiming(hit_frames=[16], transition_frames={"dash": 18})},
)
```

`timing_profile` 也可直接放一张帧表；与命名方案同时提供时，直接帧表覆盖所选方案的同名字段。修改一次连段的 `overrides` 不会修改模板或后续实例。`overrides` 的键是该连段直接子动作的零基索引；更深的连段通过自己的实例设置覆盖。

| 字段 | 含义 |
| --- | --- |
| `duration_frames` | 默认动作占用时间 |
| `transition_frames` | 接 `normal/charged/skill/burst/dash/jump/swap` 的允许衔接时刻 |
| `hit_frames` | 各伤害段相对动作开始的命中帧 |
| `effect_frame` | 姿态、角色施放效果和特殊资源状态变化的生效时刻 |
| `healing_frame` | 治疗批次时刻；默认最后一个主伤害段之后 |
| `cooldown_start_frame`, `cooldown_frames` | 冷却起点与冷却长度 |
| `energy_frame`, `energy_cost` | 普通能量扣除时刻与消耗 |
| `particle_frame`, `particle_count`, `particle_delay_frames` | 产球时刻、数量和拾取延迟 |
| `periodic_first_frame`, `periodic_interval_frames` | 本次创建后台效果的首次延迟和间隔 |
| `periodic_duration_frames`, `periodic_count` | 后台效果的持续时间和次数上限 |
| `persist_hits` | 切人或衔接新动作后，尚未命中的攻击是否继续存在 |
| `aura_units`, `icd_frames`, `icd_hits`, `icd_group`, `blunt` | 附着量、附着冷却、命中计数、共用组和钝击标记 |
| `hit_applications` | 按原始伤害段零基索引覆盖附着字段，值为 `AttachmentConfig` |
| `provisional` | 是否为暂定值 |

附着字段仍可直接写在 `ActionTiming` 中，作为整个动作的默认值；`hit_applications` 用于逐段覆盖。例如两段攻击中第一段不附着，第二段施加 2U 且无附着时间冷却：

```python
from gi_simulator import ActionTiming, AttachmentConfig

timing = ActionTiming(
    duration_frames=40, hit_frames=[10, 30],
    aura_units=1, icd_group="skill", icd_frames=150, icd_hits=3,
    hit_applications={
        0: AttachmentConfig(aura_units=0),
        1: AttachmentConfig(aura_units=2, icd_frames=0),
    },
)
```

逐段覆盖遵循内置配置 → profile → 模板 → 实例的优先级，按段索引和字段合并；最终以合并后的动作默认值为底，再应用该段覆盖。`None` 或未填表示继承，显式 `0` 保留；合并完成后检查索引不得越过 `hit_frames`。JSON 中的索引写为字符串，例如 `"0"`。索引对应原始伤害段，未命中不会重新编号。

元素来自角色命中前 Hook 处理后的最终 `Skill.element`，不在附着配置中重复指定。`aura_units=0` 的元素伤害段既不附着，也不推进 ICD；未命中同样不推进。物理钝击/下落的碎冰判定独立于元素附着量。添加新角色时应逐段核对附着量、ICD 与共用组，避免未经核实地使用兼容默认值。

后台伤害的命中帧也可通过它自己的动作键配置，例如 `furina.usher`。不修改周期参数时，增加连段总时长不会延长后台效果。技能产生的后台效果独立存在，取消前台动作不会删除已召唤的后台效果；`persist_hits=False` 撤销该动作剩余主命中及其尚未结算的收尾。

`total_frames` 只补末尾等待，不缩放内部任何事件。小于允许结束时刻时报告冲突指令；需要等尾伤，应显式增加等待。允许继续存在的攻击可以跨连段命中。`start_frame` 相对于当前连段起点；无连段时相对当前轮次起点。早于前一动作允许衔接时间直接报错，不自动向后挪动。`Repeat` 内部的显式起点以该重复组起点为参照。

`attack_speed={"skirk": 0.2}` 表示 20% 攻速加成，范围为 0–0.6。内置普通攻击的衔接/占用时间采用攻速公式，内置命中帧保持其规则；自定义覆盖字段始终作为最终帧数使用，不再次修正。前序动作相关的起手修正也只作用于内置字段。

## 运行和结算顺序

事件队列按帧、优先级和插入顺序排序。同帧到期先执行，已安排的事件按稳定顺序处理完后再执行用户指令。刷新效果更换实例版本，旧到期任务不会误删新效果。多段动作使用同一套逐段伤害步骤，后台攻击可以插入其间；治疗按批次结算并通知全队 Hook。

施放只执行一次。装备施放触发位于动作开始；角色状态按 `effect_frame` 生效。每次命中动态读取当前属性与敌人状态；本次命中产生的后置增益从后续伤害起生效。当前已适配的机制使用动态面板；`snapshot=True` 会明确拒绝执行，扩展锁面板机制时须先提供对应属性快照适配，不能将其默认为动态计算。

普通能量默认满额，血量默认满额，特殊资源采用角色模型初始值。粒子按拾取时的前台、队伍人数、元素与充能效率分配；直接回能不会乘充能效率，已由旧机制应用的回能不会重复入账。冷却、能量或特殊资源不足立即停止并保留已执行结果；程序不会自动补等待。

概率机制与暴击使用每次运行独立的 `Random(seed)`，默认种子 0。`total_damage` 是实际抽样伤害，命中日志同时保留单击期望值。日志开关不改变抽样顺序。

自动反应支持火、水、冰附着及衰减、附着冷却、非冻结目标的蒸发/融化、冻结与冻结免疫目标，以及受支持钝击/下落攻击的碎冰。碎冰使用固定版本的等级基数、精通和物理抗性，不吃普通伤害加成或防御区。雷、风、岩、草的正附着量自动处理仍明确报错；零附着量的伤害段不进入自动反应处理。当前目标使用聚合水冰附着，不模拟空间、韧性削减或部分冻结抗性。

火攻击冻结目标需要处理冻结层与底层附着，当前未实现。正附着量火攻击通过 ICD 后会在本击伤害入账前报错，钝击火攻击也不绕过限制；无附着、未命中或被 ICD 阻止的火攻击不触发此错误。

蒸发/融化的伤害倍率复用单次伤害计算器。附着消耗单独计算：火触发蒸发、冰触发融化消耗输入量的 0.5 倍；水触发蒸发、火触发融化消耗输入量的 2 倍，最多消耗现存量；反应后不把超出的触发量留作新附着。新附着采用 0.8 倍留存量及既有持续时间公式；重复火附着增加剩余量时更新衰减速率，水冰保持原衰减速率。规则来源：[KQM 元素量理论](https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory)。

每段在角色 `before_hit` 后准备反应，将增幅类型传入本段伤害计算；完成伤害与命中钩子后再提交附着/ICD、发布反应事件。反应产生的 Buff 从后续命中生效，不回溯影响触发命中。同帧多段按队列顺序逐段提交状态，后一段可读取前一段消耗后的附着。`reaction`/`aura` 日志记录原始段索引、触发元素、输入量、实际消耗及倍率；`damage` 日志也包含本段反应倍率。

`ScheduledEvent(frame=..., event=...)` 可安排现有 `ReactionEvent`、`NightsoulBurstEvent`、`VortexEvent`、`StellarDamageEvent`。结果记录这些外部输入假设。星扩散输入沿用旧接口输出属性修正报告，不凭这些报告推测完整星扩散伤害并计入总伤害；辉耀延长同样作为外部机制报告保留。

## 角色与装备适配

- 爱可菲：冷冻柜独立攻击、复苏治疗、减抗、C1/C2/C4/C6次数和窗口、实际概率回能、前台普重下落触发追击。
- 芙宁娜：三种沙龙成员独立周期、歌者与始基力切换、扣血和溢出治疗、气氛值、爆发窗口、C4间隔与C6治疗延长。
- 丝柯克：姿态与蛇之狡谋消耗、裂隙生成/吸收/到期、凋尽、死亡渡越、C1/C6追击、独立六命层数、显式受击反击。
- 沃雅妮莎：号角、治疗、领唱合唱次数、减抗、C1/C2/C4/C6、独立生命层数和外部漩涡/星扩散事件。
- 现有五把武器、四套圣遗物沿用注册 Hook，自动处理施放、命中、暴击、治疗、切人和内部冷却。

各机制的触发来源、状态变化、生命周期及对应测试由现有文档生成器输出至 `docs/characters/`、`docs/weapons/`、`docs/artifacts/`：

```powershell
python scripts/generate_mechanism_docs.py
python scripts/generate_mechanism_docs.py --check
```

## 循环、输出和文件

`Rotation(repeat=2)` 重复流程；也可在 `rotations` 中分别填写首轮与后续轮次。跨轮保留当前血量、能量、冷却、增益、附着和后台效果。伤害在发生时计入正在执行的轮次，同时保留原始施放帧。同帧先于新轮次指令处理的事件计入前一轮。最后一轮结束即停止，队列中的未来事件不自动延长战斗。

结果包含完成状态、错误、总伤害、DPS、角色/技能伤害及占比、各轮统计、事件明细、最终状态和时序假设。JSON 和 CSV 均不导出手法配置中的指令位置。明细含动作开始/结束/取消/结算、命中、治疗、生命、资源、反应、增益、召唤物及触发机制。CSV 的列为 `frame,seconds,sequence,kind,actor,rotation,details`，其中 `details` 是 JSON 字符串，便于保留各事件不同字段。最终状态用于检查结果，不是可直接恢复事件队列的存档。

```python
from pathlib import Path
from gi_simulator import BattleRequest, BattleResult
Path("request.json").write_text(request.model_dump_json(indent=2), encoding="utf-8")
restored = BattleRequest.model_validate_json(Path("request.json").read_text(encoding="utf-8"))
Path("result.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
assert BattleResult.model_validate_json(result.model_dump_json()).model_dump() == result.model_dump()
Path("events.csv").write_text(result.to_csv(), encoding="utf-8-sig")
```

战斗配置序列化采用构造器输入单位，例如倍率 200、暴击率增益 20；与旧伤害结果中的比值输出区分。角色可写名字，或写 `{id, level, ascension, stats}`；导入 Enka 装备仍使用既有的转换接口，角色和武器/圣遗物分开配置。

战斗请求与结果模型位于 `models/battle.py`，用户配置模型位于 `models/battle_config.py`，内置帧表位于 `data/battle_timings.json`。`battle/` 中的 `config.py` 加载并转换用户配置，`timing.py` 按需加载、校验、缓存并选择和合并时序，`rotation.py` 展开连段，`runtime.py` 调度队列并结算，`adapters.py` 协调通用状态到期、周期和追击，`context.py` 绑定已注册时间适配器，`hooks.py` 定义时间回调，`aura.py` 管理附着冷却、水冰衰减、冻结和碎冰，`serialization.py` 转换配置单位。直接运行入口为 `scripts/run_battle.py`。

## 扩展角色与装备的战斗行为

单次计算与战斗模拟共用现有机制 Hook、事件和效果应用逻辑。伤害、治疗、增益、产球和追击描述继续由角色／装备机制产生；只有依赖帧数、触发间隔或随机抽样的部分放进对应模块的 `battle.py`。

在现有 `CharacterRegistration` 或 `EquipmentRegistration` 中填写可选的 `battle_adapter_loader`，例如 `"gi_simulator.skills.skirk.battle:battle_adapter"`。加载器返回 `gi_simulator.battle.hooks.BattleAdapter`；每场战斗单独加载队伍角色、已装备武器和达到套装件数要求的圣遗物。导入和注册不会加载适配器或读取帧表。未提供加载器时使用无回调的默认适配器。

角色元数据 `normal_count` 控制连续普攻段数，默认 4；`energy_max` 为可选的战斗能量上限覆盖，未指定时沿用角色注册值。它不改变单次计算的能量校验。现有时序配置格式、默认值和覆盖优先级保持不变。

| 时间回调 | 调用位置与职责 |
|---|---|
| `resolve_action(state, key)`、`timing_key(state, key)` | 返回姿态对应动作、内置时序键；配置覆盖仍按原动作键查找 |
| `adjust_timing` | 通用攻速修正后调整专属衔接帧；通过 `origins` 仅调整内置字段 |
| `prepare_inputs`、`prepare_hit` | 为全队填充现有触发输入；可能多次执行，不能在这里消耗资源或随机抽样 |
| `sample_cast`、`roll_hit` | 分别在动作生效前、暴击抽样后准备额外随机触发结果 |
| `resolved`、`observe_hit`、`after_hit`、`finish` | 分别处理行动者命中时序、全队命中观察、原子命中结算后的间隔更新、动作收尾 |
| `state_event`、`expire_state` | 前者返回 `True` 表示自行管理此次事件的生命周期，返回 `False` 继续通用到期调度；后者返回 `True` 表示已经清理该状态 |
| `configure_period`、`refresh_period`、`allow_tick`、`expire_period` | 调整周期参数、延长已有周期、检查本次周期能否执行、清理结束状态 |
| `followup_delay` | 返回追击延迟帧数；不识别的追击返回 `None`，无人支持时明确报错 |
| `before_switch`、`after_switch` | 分别通知离场、入场角色及其装备 |
| `on_event`、`report` | 在现有事件处理之后补充时间行为，或将角色报告转换为已有状态事件 |

完整参数类型见 `battle/hooks.py`。`configure_period` 使用 `PeriodTiming(first, interval, count)`；`refresh_period` 返回 `True` 表示已延长旧周期，通用调度器不再重建周期。

回调通过 `BattleContext` 访问引擎持有的状态和既有调度能力，包括 `schedule`、`ready/gate`、`random`、`start_action`、产球、周期和日志。触发间隔、私有版本和独立层数记录按持有者与扩展标识隔离。回调不得替换整个请求或直接操作事件堆，效果仍通过现有模型和应用入口流转。

时间回调按队伍顺序执行，同一成员内依次为角色、武器、圣遗物声明顺序。行动者专属阶段与全队观察阶段分开，现有机制 Hook 的顺序不变。`roll_hit` 在伤害记录前执行，`resolved` 和 `observe_hit` 在记录后、原子命中收尾前执行；`after_hit` 在原子命中结束后执行。`on_event` 不会再次执行角色或装备的机制 Hook。自定义状态事件应使用扩展专属键，避免与同持有者的其他效果重名。

芙宁娜、沃雅妮莎、静水的到期清理及丝柯克的姿态清理由共享内部函数完成。公开到期与切人接口继续返回独立副本；战斗层使用就地处理，保留定时回调引用的状态对象。没有到期处理器的定时状态在到期时报错，不会套用其他角色规则。

附着配置描述每次攻击的输入，`aura.py` 中的 `Aura` 维护敌人实际剩余附着，`ElementalSystem` 协调 ICD、反应准备和提交。内部 `ReactionResolution` 保存待提交状态，准备时不修改实时附着或发布事件。未配置时仍使用 1U、150 帧、3 次命中的附着规则；共用组按角色隔离，普通攻击默认共用 `normal`，其它按动作键分组。自动反应通过既有 `ReactionEvent` 通知机制与时间适配器，丝柯克自行判断裂隙间隔；碎冰仍使用原公式。单次 `calculate_action` 的显式蒸发/融化接口保持不变。

## 数据精度与当前边界

爱可菲后台攻击/复苏采用 58.5 帧周期并按累计时间取整；芙宁娜沙龙采用测量均值和固定传播延迟，未抽样位置/移动导致的时间扰动；丝柯克部分追击延迟采用暂定值。

沃雅妮莎的动画和命中帧、部分下落动作仍明确标为暂定值。沃雅妮莎技能冷却16秒、爆发冷却15秒、爆发能量60来自本地天赋参数；产球尚无本地可追溯测量，暂定为0，必须在进行充能结论前通过 `particle_count/particle_frame` 替换。暂定记录会进入 `assumptions`，不会伪装为测量结果。必要帧表缺失的动作会拒绝执行。自定义数据不修改内置数据。

本版默认单目标、敌人不死亡、不额外掉球、动作命中；单次动作可设 `hit=False`。不模拟体力、地形、位移、卡肉、多目标空间、完整七元素反应、配装优化或自动生成手法。
