# 用户编排与按帧战斗

使用 Python 3.12。用户填写动作，`simulate_battle()` 按顺序执行；`validate_battle()` 在独立状态副本上运行相同的调度流程，返回错误列表。注册、Hook 和原有同步计算接口继续保留。

## 直接运行与配置文件

在 IDE 中选择已安装项目依赖的 Python 3.12 或更高版本解释器，打开 `scripts/run_battle.py` 并点击运行。脚本根据自身位置定位仓库，自动读取 `examples/battle.run.json`，支持从任意工作目录启动。

| 文件 | 用户填写的内容 |
| --- | --- |
| `examples/battle.run.json` | 队伍文件 `team`、手法文件 `sequence`、结果文件 `output`、文本文件 `text`、`seed`、`damage_mode`、`log_mode`、兼容开关 `detailed_log`、`validate_only` |
| `examples/battle.team.json` | `party` 中的角色、命座、武器、圣遗物、`talents`，以及敌人、开场前台和初始状态 |
| `examples/battle.json` | 角色动作顺序、重复次数和主动等待秒数 |

运行配置里的相对路径以运行配置文件所在目录为基准。示例默认输出 `.cache/battle/result.json` 和 `.cache/battle/attacks.txt`，父目录自动创建。`output`、`text` 都可以省略或填 `null`。`validate_only: true` 会在独立状态上运行同一调度流程并打印校验结果，所有输出文件均不写入。输出路径必须与输入文件及其他输出路径不同。

`seed` 默认 0。`damage_mode` 可选 `sampled`（默认，按暴击抽样结果记伤害）或 `expected`（每段按期望伤害入账，示例配置使用此模式），说明见[运行和结算顺序](#运行和结算顺序)。`log_mode` 可选 `full`（完整事件）、`attacks`（每段伤害与本击 Buff）、`none`（不保留事件）；显式填写时优先于 `detailed_log`。省略或填 `null` 时仍沿用旧开关：`detailed_log` 默认 `true`，对应 `full`，`false` 对应 `none`。关闭明细仍保留总伤害、统计、最终状态与反应结果。运行配置还支持 `max_frames`（默认 216000）和 `max_events`（默认 200000）上限。脚本成功返回 0，战斗中止返回 1，配置或文件错误返回 2。

### 只看攻击与本击 Buff

在运行配置中添加 `"log_mode": "attacks"` 和 `"text": "../.cache/battle/attacks.txt"`。示例配置已启用；旧配置不会自动改成精简模式。JSON 的 `logs` 中每条记录对应一次实际对敌伤害，包含零伤害、后台攻击、感电/燃烧、草原核及月/星反应；未命中、取消、无伤害施放、治疗和附着变化不单独列出。错误仍保存在结果顶层。

Python 中使用 `request.log_mode = "attacks"`、`result = simulate_battle(request)`，再调用 `print(result.format_attacks())`。格式化只读取已保存的数据，不调用技能或消耗次数。`full` 模式同样可用此方法获得攻击视图；`none` 模式返回空字符串，文本文件仅有换行。控制台运行脚本仍只打印原有汇总。

伤害记录的 `details.buff_usages` 保存名称、来源、受益角色、实际参与字段和值；普通伤害结果为 `DamageResult.buff_usages`，反应伤害保存在各 `ReactionContribution.buff_usages`。数值沿用结果单位（例如 `0.2`），文本显示百分数（`+20%`）。来源缺失显示“外部输入”；旧结果没有快照显示“Buff 明细未记录”，新结果没有适用增益显示“无”。角色名随结果的 `character_names` 保存，JSON 往返后仍可直接阅读。

只列经过类型、元素、反应范围和互斥筛选后实际进入公式的输入，不估算某个 Buff 单独增加的伤害。角色基础面板、武器基础属性和圣遗物主副词条不重复列为增益；装备被动和套装效果仍列出。敌方减抗、减防包含在本击记录中。附加基础伤害、天赋倍率和资源倍率标记为“本击修正”。命中后获得的增益仅影响下一次结算；感电/燃烧的进攻来源标记“锁定快照”，实际动态读取的抗性仍来自伤害发生时。

多人反应只输出一次总伤害，随后按实际归属列出贡献者及各自 Buff；贡献金额合计等于该次总伤害。运行 `python -m examples.battle` 会按运行配置写出完整结果和攻击文本。

```text
[0.000s / 0帧] 爱可菲 · demo.cryo · 第1段 · 冰伤 · 未暴击 · 伤害 187.276672
  本击 Buff：
    外部输入 / 演示攻击增益：攻击力 +20%
[0.150s / 9帧] 芙宁娜 · 月感电 · 雷伤 · 暴击 · 伤害 7522.723194
  贡献者 爱可菲：5433.592553
    外部输入 / 演示精通增益 A：元素精通 +200
  贡献者 芙宁娜：2089.130641
    外部输入 / 演示精通增益 B：元素精通 +300
```

### 队伍与动作配置

队伍配置中每名角色可添加 `"talents": {"normal": 8, "skill": 9, "burst": 10}`。三类等级省略时均为 10，采用基础天赋等级，命座加级由已有机制处理。普攻、重击和下落共用 `normal`。角色等级、命座、武器精炼及圣遗物输入沿用 [README 配装说明](README.md#2-选择角色武器和圣遗物)。队伍顶层支持 `active_index`、`enemy`、`freeze_immune`、`attack_speed`、`health_states`、`character_states`、`equipment_states`。默认第一名角色在前台、敌人90级且抗性10%、全队满血和满普通能量。

敌人抗性以百分数填写。`"resistance": 10` 表示所有元素和物理都是 10%；需要按元素区分时写成字典，例如 `"enemy": {"level": 90, "resistance": {"default": 10, "cryo": 50, "physical": 30}}`。未列出的元素使用 `default`，省略 `default` 时为 10%；物理写 `physical` 或 `none`，元素名也可用 `Ice`、`Water` 等 Enka 取值。直伤、剧变/月/星反应伤害都按本次伤害的元素读取对应抗性，减抗仍在其上扣除。也可以分开写 `"resistance": 10, "element_resistance": {"cryo": 50}`，但不能与字典写法同时使用。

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

`examples/battle.json` 使用下列队伍与两轮手法，`examples/battle.py` 通过 `run_battle_config()` 读取这三份配置并写入结果文件。命座统一在 `examples/battle.team.json` 的 `party[].constellation` 中配置，代码不再提供覆盖参数。所有武器均为90级，天赋基础等级均为10，命座及队伍天赋加成由机制计算。圣遗物使用简洁手动格式：`main_stats` 指定沙杯冠主词条，`substats` 填写五件副词条合计，`sets` 指定套装。加载时自动补齐五星满级花、羽和其他主词条，不再保存 `roll_counts`。

| 角色 | 等级／命座 | 武器 | 四件套 | 沙／杯／冠 | 副词条合计 |
|---|---|---|---|---|---|
| 芙宁娜 | 90／6命 | 精5西风剑 | 烬城勇者绘卷 | 充能／生命／暴击 | 生命29.73%、暴击26.44%、暴伤52.84%、充能44.04% |
| 爱可菲 | 100／6命 | 精5香韵奏者 | 黄金剧团 | 攻击／冰伤／暴伤 | 攻击9.91%、暴击26.44%、暴伤33.025%、充能115.6% |
| 沃雅妮莎 | 90／6命 | 精5讨龙英杰谭 | 千岩牢固 | 生命／生命／生命 | 生命49.55%、固定生命5078.8 |
| 丝柯克 | 90／6命 | 精1苍耀 | 深廊终曲 | 攻击／冰伤／暴伤 | 攻击39.64%、暴击33.05%、暴伤79.26% |

每轮顺序：芙宁娜 E Q → 爱可菲 E Q → 沃雅妮莎 E → 丝柯克 E、五段普攻、Q、五段普攻、重击、五段普攻、闪避、五段普攻。这里的五段普攻是连续5次 `normal`，由姿态自动映射强化动作。每轮结束后显式等待4秒，再进入下一轮；第二轮也保留这一完整轮次的末尾等待。初始能量沿用默认满能量，循环中不补充外部能量或重置冷却。配装在种子0～19下均验证可完成两轮，未进行配装最优化。

程序内可使用 `load_battle_config(path)` 得到 `BattleRequest`，或使用 `run_battle_config(path)` 加载、运行和输出。后者返回 `BattleResult`；仅校验模式也返回独立试运行的结果。配置和文件错误抛出异常，战斗中的动作失败保存在 `BattleResult.error` 和 `error_path`。`error_path` 仅用于内存中的诊断和终端报错，不写入结果文件。

## 圣遗物输入方式

`party` 中每名角色的 `artifacts` 可选择以下三种格式。不同角色可使用不同模式；同一个配装只使用一种。百分比按百分数填写，例如 `crit_rate: 33.05` 表示增加33.05个百分点。套装统一在 `sets` 中指定，效果由模拟器加入。

这些配装字典也可直接传给 Python 的 `build_artifacts()`；JSON 和各 `artifacts_from_*()` 便捷函数共用输入转换、属性校验与套装处理。

手动汇总：选择沙、杯、冠主词条，填写五件副词条合计（不含主词条）。花、羽和沙杯冠主词条均按五星满级自动生成。当前示例使用此格式。

```json
{
  "mode": "manual",
  "main_stats": {"sands": "attack_percent", "goblet": "cryo_damage_bonus", "circlet": "crit_damage"},
  "substats": {"crit_rate": 30, "crit_damage": 60},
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

已有 `manual`、`rolls` 和 Enka 配装对象导出的展开 JSON 仍可加载。逐件手动填写的 `mode: "pieces"` 已移除；Enka 导入保留。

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
| `icd_sequence`, `hits_cores` | 单计时窗口内的有限附着量乘数序列；是否命中草原核 |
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

概率机制与暴击使用每次运行独立的 `Random(seed)`，默认种子 0。默认 `damage_mode="sampled"` 时，`total_damage` 是实际抽样伤害，命中日志同时保留单击期望值。日志开关不改变抽样顺序。

`damage_mode="expected"` 时，每段直伤和反应伤害都按期望值入账，`total_damage`、角色/技能占比和 DPS 都是期望值之和；多人贡献的月/星反应按各贡献者的期望份额归属。暴击仍照常抽样，抽样次数和顺序与同种子的抽样模式完全一致，只用于“暴击时触发”的效果（如西风产球）；产球数量、概率触发等改变状态的随机同样照常抽样。因此一次运行得到的是“这条状态路径上的精确期望伤害”，暴击带来的波动被消除；只有当随机结果改变了能量、Buff 覆盖等状态时，不同种子之间才会有差异。攻击文本中这类命中标为“期望值”，JSON 日志仍保留 `critical` 抽样结果。

自动反应支持七元素输入及全部普通反应；风、岩不作为普通留存附着。冻结、原激化、燃烧层与普通元素分别保存，附着来源各自记录余量。感电、燃烧与草原核复用事件队列，超导通过现有增益模型减抗，结晶输出晶片与护盾值。完整规则、限频和伤害公式见 [元素反应文档](docs/reactions.md)。

火攻击冻结目标可正常融化；钝击先处理碎冰，再与剩余底层附着反应。钝击判定独立于元素附着 ICD。一次输入可以产生有序反应链，例如水雷共存遇火、冰草共存遇水；结果不依赖附着字典插入顺序。

蒸发/融化的伤害倍率复用单次伤害计算器。附着消耗单独计算：火触发蒸发、冰触发融化消耗输入量的 0.5 倍；水触发蒸发、火触发融化消耗输入量的 2 倍，最多消耗现存量；反应后不把超出的触发量留作新附着。新附着采用 0.8 倍留存量及既有持续时间公式；重复火附着增加剩余量时更新衰减速率，水冰保持原衰减速率。

每段在角色 `before_hit` 后准备反应，将增幅或激化加算类型传入本段伤害计算；完成伤害与命中钩子后再提交附着/ICD、发布反应事件。准备阶段不修改实时附着。反应产生的 Buff 不回溯影响已结算伤害。同帧多段依次提交状态。`reaction`/`aura` 日志记录原始段索引、触发元素、消耗、贡献者与前后状态，独立反应伤害日志记录完整组成和规则版本。

标准 ICD 的计数触发不重置计时起点，时间触发重置计数；`0/30/60/90/150` 帧命中在 `0/90/150` 帧允许附着。默认单窗口序列为 `[1,0,0] × 8`，自定义 `icd_sequence` 可提供特殊附着量序列。附着 ICD、反应伤害限频和造物生成限频分别保存。

`reaction_context.enabled_variants` 开启 `lunar_charged/lunar_bloom/lunar_crystallize/stellar_conduct/stellar_swirl`，不与基础反应重复结算。月兆等级、月兆成员、辉映资格和草露资源独立保存。已有角色不包含所有开启者，显式能力注入会记录为模拟假设；沃雅妮莎强化星扩散但不自行开启它。直接月/星伤害使用 `Skill.reaction_damage`，默认不附着，草露消耗使用 `verdant_dew_cost`。简化 `team.json` 同样支持 `reaction_context`。

`ScheduledEvent(frame=..., event=...)` 可安排现有 `ReactionEvent`、`NightsoulBurstEvent`、`VortexEvent`、`StellarDamageEvent`。队伍中有纳塔角色（上游 `associationType` 为 `ASSOC_NATLAN`）时，任一队员造成元素伤害（含反应伤害，不含物理）会自动产生 `NightsoulBurstEvent`，冷却按纳塔角色数 1/2/3 名及以上为 18/12/9 秒（gcsim 同），日志为 `nightsoul_burst`；`BattleRequest.auto_nightsoul_burst=false` 关闭自动产生，只保留手工安排的事件。手工反应事件仍仅通知；旧星扩散伤害事件仍仅输出修正报告，不会因启用自动系统而入账伤害。自动星扩散的伤害、风旋与辉映使用通用反应生命周期，并共享沃雅妮莎已有修正与状态函数。

## 角色与装备适配

- 爱可菲：低温冷藏模式厨艺机关的独立攻击、流涌之刃（点按战技后第 83 帧出手，不附着元素，按上游冷却间隔触发）、康复食疗治疗、减抗、C1/C2/C4/C6次数和窗口、实际概率回能、前台普重下落触发追击。
- 芙宁娜：三种沙龙成员独立周期（荒性第18帧、芒性第10帧召唤，召唤后存在1736帧）、歌者与始基力切换、扣血和溢出治疗、气氛值、爆发窗口、C4间隔与C6治疗延长。下落攻击采用闲云托举状态下的帧数；`plunge_collision`（下坠期间伤害）是零时长附加段，第40帧命中，应写在 `low_plunge`/`high_plunge` 之前。
- 丝柯克：姿态与蛇之狡谋消耗、裂隙生成/吸收/到期、凋尽、死河渡断、C1/C6追击、独立六命层数、显式受击反击。
- 沃雅妮莎：唤春角笛、治疗、领唱与重唱次数、减抗、C1/C2/C4/C6、独立生命层数、自动风旋/星扩散联动与旧外部事件。
- 申鹤：点按/长按冰翎（每名角色独立计数，第 3/32 帧施加，覆盖旧次数）、突破四队伍增伤、箓灵领域减抗与场上角色增益（第 47 帧生效）、持续伤害（首跳第 82 帧，按 58.5 帧均匀间隔近似 gcsim 的成组出伤，12 次，二命 18 次）、C1 两次战技充能、C4 霜霄诀叠层与释放、C6 普重不消耗冰翎。领域持续伤害按命中时的面板计算，不锁定施放时面板；下落攻击帧为暂定值。
- 茜特菈莉：伊兹帕帕与夜魂加持（第 18 帧，20 秒）、夜魂值与白燧（每 6 帧消耗 0.8 点，霜陨风暴每 59 帧一次，耗尽结束，六命常驻）、冰风暴与宿灵之髑（冰风暴命中后 87～117 帧随机爆炸，使用战斗种子）、突破一冻结/融化减抗与夜魂值、突破四精通增伤、C1 星刃、C2 精通、C4 黑星（57 帧后爆炸）、C6 秘律之数。夜魂加持期间她触发的反应事件带 `nightsoul_blessing`，烬城勇者绘卷据此给出夜魂加成。白曜护盾只记录吸收量，不模拟承伤；夜魂迸发由战斗自动产生（见下文），突破四据此恢复夜魂值；单目标只召唤一个宿灵之髑；下落攻击帧为暂定值。
- 夜兰：玄掷玲珑在当前场上角色开始普通攻击时触发协同攻击（每 60 帧至多一次，三支水箭在触发后 20/26/32 帧命中，二命水箭 17 帧，1.8 秒一次），夜兰战技命中也会触发；突破四按整秒累计；`charged_attack` 在破局状态下自动改为破局矢，战技命中按战斗种子以 34% 概率重新获得破局；六命运筹帷幄期间 `normal` 改为破局矢（共 5 支）；C1 两次战技充能、C4 全队生命值。`aimed_shot` 可写为未蓄力瞄准射击。单目标只标记一名敌人；不模拟 gcsim 中按场上角色的协同攻击起手延迟；未实现长按战技；下落攻击帧为暂定值。
- 行秋：虹剑势在当前场上角色开始普通攻击时召唤剑雨（每 60 帧至多一次，20 帧后命中，2/3 柄交替，六命 2/3/5 循环且五柄波回能）；雨帘剑在动作带 `incoming_damage` 时按减伤比例与水伤换算减伤并破碎一柄（虹剑势期间维持最大数量），突破一在破碎与到期时（每柄一次）治疗当前场上角色；C2 延长与减抗、C4 战技增伤。不模拟雨帘剑对自身和近身敌人的水元素附着（gcsim 以每 135 帧一次的周围附着近似）；不模拟起手延迟；下落攻击帧为暂定值。
- 枫原万叶：千早振后 10 秒内的 `high_plunge` 自动改为乱岚拨止（点按 36 帧、长按 41 帧命中）；元素转化按敌人当前附着检查（战技从第 1 帧起每 6 帧至命中前，爆发从第 81 帧起每 18 帧共 17 次，优先火、水、雷、冰），突破一附加伤害比乱岚拨止早一帧；流风秋野首跳 140 帧、每 117 帧共 5 次；突破四在万叶触发扩散/星扩散时按当时元素精通给全队对应元素增伤 8 秒；C1 冷却 -10% 且爆发重置战技、C2 精通、C4 低能量回能、C6 风附魔与增伤。不检查队友或环境的元素、不模拟滑翔与四命滑翔回能、领域持续伤害不锁定面板。
- 奥黛塔：在队时开启星超导/星扩散；独舞倒影首跳在战技召唤后 134 帧（爆发后 252 帧），拂羽→旋翼 109 帧、旋翼→拂羽 125 帧；战技或爆发后 6 秒内的 `skill` 自动改为破晓终奏（独立冷却，终奏按奥黛塔辉映选择星超导/星扩散，之后 20 秒舞步附带星烁伤害，共舞期间倒影暂停）；辉映从元素系统同步；华彩在奥黛塔后台时每 59.25 帧转移；雪鹄之梦、星耀祝礼基础伤害、华彩、四命半额与六命擢升在星烁反应伤害结算前按贡献者修正；突破四以倍率乘区作用于她的直接星烁伤害；C4 协同攻击 5 帧后命中。单目标视为始终在倒影与领域范围内；战技产球按 12 秒限频只计点按战技；下落攻击帧为暂定值。
- 桑多涅：在队时开启星超导/星扩散；`charged_attack` 为一次完整的解算：射线次数按当前解算功率的剩余空间决定（至多 3 次，一命 6 次），从待机/冲刺/跳跃/切人起手多 25 帧前摇，首跳 18 帧，扫射按 gcsim 间隔序列，射线每 60 帧一次（六命自第 3 次起追加集束射线），结束后一次性计入功率提升；剩余空间不足一次射线时只扫射到功率达到 100（再 19 帧）后结束；功率达到 100 进入功率过载，此时重击改为 3 次过载射击（暂定）；不在解算时每 30 帧降低 2.5 点（后台 ×3），战技立即降低 100 点；射线、第二枚棱晶弹与爆发光束在命中时按桑多涅辉映转为星烁伤害；改进战术、二命暴伤叠层、四命协同攻击（15 帧后命中）、六命擢升。不支持指定射线次数或时长；功率在一次重击内的逐帧变化不单独模拟；下落攻击帧为暂定值。
- 薇斯纳：在队时只开启星扩散（冰扩散转为星扩散），薇斯纳只进入辉映·星扩散；`skill` 进入 15 秒巡风列装（两层剑气，冷却 18 秒），模式中的 `skill` 自动改为翔风剑（无冷却，每次消耗一层剑气，境界一→二→三阶；三阶施放 3 次、一命 4 次后在其伤害结算后退出并清除剑气）；模式中普攻、重击、下落攻击转为风元素并在该段最后命中后 10 帧唤出风翎（三段、六段、重击与坠地冲击 2 枚，其余 1 枚；同段两枚相隔 4 帧），每枚风翎恢复六分之一层剑气（至多 3 层），风翎与灵剑各用独立的附着计数；爆发获得一层剑气；灵剑在命中时按辉映转为星扩散伤害；整肃每层独立 20 秒（按施放时获得，本次灵剑即受益），施放战技或切人退场时清除；突破四按队伍元素构成、二命满层攻击力、六命施放三阶翔风剑后 5 秒内的普攻或 `skill` 自动改为翔风剑·变移。剑气上限、风翎恢复量与每段风翎数来自资料站；全部动作帧与战技产球（3 个）为暂定值。
- 法尔伽：转化元素按队伍火、水、雷、冰的优先级确定；`skill`（点按）进入 12 秒狂飙突进（退场即结束，元素爆发延长 2.3 秒），四风将起的两次可用次数全部进入 11 秒冷却并依次恢复（一命立即恢复一次），狂飙突进普攻每段缩短当前恢复 0.5 秒（每次模式至多 15 次，不溢出到下一次），以上按 gcsim；模式中且队伍有转化元素时 `skill` 自动改为四风将起，有可用次数（或六命免费）时 `charged_attack` 自动改为苍噬，其余重击为狂飙突进重击，不可下落攻击；双剑的转化元素与风元素按 gcsim 的命中顺序与各自的附着计数；普攻从待机、冲刺、跳跃、切人起手多 5 帧前摇，重击（含苍噬）非普攻、重击之后起手多 14 帧；苍牙之誓按每名角色的扩散/星扩散 1 秒一层；二命额外攻击 10 帧后命中且不附着元素（暂定）。队伍有魔导·秘仪（至少两名魔女会成员）时普攻每段缩短 1 秒（gcsim）；不支持长按战技与突破天赋「归风的凯歌」；下落攻击帧为暂定值。
- 砂糖：一命元素战技两次可使用次数（依次恢复）；元素爆发不造成初始伤害，大型风灵首跳在施放后 137 帧、每 113 帧，持续到 6 秒（二命 8 秒）后 5 帧，即 3 跳（二命 4 跳）；元素转化从第 136 帧起每 18 帧按敌人当前附着检查（火、水、雷、冰优先），只转化一次，之后每跳附加对应元素伤害；突破一在砂糖触发扩散/星扩散（星扩散视为冰）时为对应元素的其他队员提高元素精通；突破四在战技或每跳命中时按当时元素精通给其他队员 8 秒元素精通；四命普攻、重击命中每 0.1 秒至多计数一次，每 7 次按战斗随机数缩短元素战技冷却 1～7 秒（多次可使用次数时缩短排在最前的一次，不溢出）；六命对应元素伤害加成持续到大型风灵结束。从普攻、重击衔接重击省去 15 帧前摇；魔导·秘仪时（gcsim）施放战技为全队、施放爆发为魔女会成员提高普攻、重击、下落、战技与爆发伤害，六命魔女会成员的元素加成另加 8.57%；不模拟冲刺被战技、爆发取消；下坠期间伤害帧为暂定值。
- 现有武器与圣遗物沿用注册 Hook，自动处理施放、命中、暴击、治疗、切人和内部冷却。息灾的圆顿在施放战技后每 60 帧叠一层（刷新时保留层数与计时），装备者在后台时攻击力提升翻倍。祭星者之望在装备者发出护盾事件（如茜特菈莉战技的 `ShieldEvent`）时获得 15 秒照夜之镜（14 秒限频），只为当前场上角色增伤；护盾不模拟承伤。祭礼剑在装备者在场且战技处于冷却中时，每段战技伤害按战斗随机数判定，成功则重置战技冷却（含多次充能的恢复）并进入限频。苍古自由之誓在装备者触发任意反应时获得奋起之符（0.5 秒一次），两枚时全队获得 12 秒抗争之歌，之后 20 秒不再获得；同类「千年的大乐章」效果按互斥组取最强。冰风迷途的勇士四件套按本次命中附着后的敌人状态（冰元素 20%、冻结 40%）提高暴击率，与 gcsim 一致；不作用于独立反应伤害。昔日宗室之仪四件套在装备者施放元素爆发时（动作键以 `burst` 开头）为全队施加 12 秒攻击力提升，多名装备者不叠加；施放时即生效，装备者本次爆发也享受（未模拟 gcsim 的个别角色特例）。翠绿之影四件套为装备者参与的扩散/星扩散提供反应加成，在场的装备者触发扩散后按扩散元素（星扩散为冰）降低敌人抗性 10 秒，同元素不叠加；减抗在反应事件分发时施加，与同一次扩散伤害的先后沿用引擎现有顺序。漩流颂歌在装备者进行治疗（前后台均可）后叠加告真的蜜酿（刷新共用的 10 秒，至多 3 层；描述未说明各层是否独立计时与触发间隔，按此默认），攻击力提升按装备者当时的生命值上限只给当前场上角色；队伍中角色触发冻结或星扩散后 5 秒内生命值与攻击力提升 ×1.75（含每层上限）。蝶变在装备者在场施放元素战技（含注册的 `skill_casts`，如翔风剑）或元素爆发时依次获得忠忱之风（暴伤）、叛弃之风（装备者的星扩散反应增伤）、丰获之风（回能，4 秒限频；限频中顺序照常推进），退场时移除效果并重置顺序与限频（gcsim 同）。超越之匙在装备者的重击命中时叠加超越（每 0.2 秒一层，共用 5 秒持续时间并刷新，至多 3 层，gcsim 同），按层数提高装备者的星超导与星扩散反应伤害。星鹫赤羽在装备者在场触发扩散或星扩散后 12 秒提高攻击力（gcsim 只计装备者在场时自己的反应），重击与元素爆发增伤按队伍中与装备者元素不同的角色数（1 名 / 至少 2 名）取值。寝正月初晴的扩散（6 秒）、战技命中（9 秒）、爆发命中（30 秒）三项元素精通各自计时；按 gcsim 只计装备者在场时自己的扩散与命中。血红之证四件套在装备者触发星扩散（前后台均可）后 10 秒提高暴击率与装备者的星扩散反应伤害。影中沉凝的幻灭四件套常驻提高装备者参与的超导与星超导伤害；装备者命中带有超导物理减抗（星超导领域每轮施加同一效果）的敌人时本次暴击率提高 16%。天之美赐四件套只对魔女会装备者生效（名单见 `catalog/affiliations.py`，按 gcsim）：施放元素战技后 20 秒全队获得装备者元素伤害加成，同元素不叠加；队伍至少两名魔女会成员（魔导·秘仪）时提升至 40%，并按当前场上角色的元素另加 40%（与装备者元素相同时不重复，随切人即时变化；gcsim 在切人时施加并保持到下次切人）。

各机制的触发来源、状态变化、生命周期及对应测试由现有文档生成器输出至 `docs/characters/`、`docs/weapons/`、`docs/artifacts/`：

```powershell
python scripts/generate_mechanism_docs.py
python scripts/generate_mechanism_docs.py --check
```

## 循环、输出和文件

`Rotation(repeat=2)` 重复流程；也可在 `rotations` 中分别填写首轮与后续轮次。跨轮保留当前血量、能量、冷却、增益、附着和后台效果。伤害在发生时计入正在执行的轮次，同时保留原始施放帧。同帧先于新轮次指令处理的事件计入前一轮。最后一轮结束即停止，队列中的未来事件不自动延长战斗。

结果包含完成状态、错误、总伤害、DPS、角色/技能伤害及占比、各轮统计、事件明细、最终状态和时序假设。多人反应按加权贡献分摊角色统计，总伤害只计一次。`reaction_outputs` 保存晶片护盾、潜在自伤与资源输出，关闭详细日志仍保留；`final_state.reactions` 保存反应最终状态。JSON 不导出手法配置中的指令位置。最终状态用于检查结果，不是可直接恢复事件队列的存档。

```python
from pathlib import Path
from gi_simulator import BattleRequest, BattleResult
Path("request.json").write_text(request.model_dump_json(indent=2), encoding="utf-8")
restored = BattleRequest.model_validate_json(Path("request.json").read_text(encoding="utf-8"))
Path("result.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
assert BattleResult.model_validate_json(result.model_dump_json()).model_dump() == result.model_dump()
Path("attacks.txt").write_text(result.format_attacks(), encoding="utf-8")
```

战斗配置序列化采用构造器输入单位，例如倍率 200、暴击率增益 20；与旧伤害结果中的比值输出区分。角色可写名字，或写 `{id, level, ascension, stats}`；导入 Enka 装备仍使用既有的转换接口，角色和武器/圣遗物分开配置。

战斗请求与结果模型位于 `models/battle.py`，用户配置模型位于 `models/battle_config.py`，内置帧表位于 `data/battle_timings.json`。`battle/` 中的 `config.py` 加载配置，`timing.py` 合并时序，`rotation.py` 展开连段，`runtime.py` 调度并结算，`adapters.py` 协调通用状态、周期和追击，`context.py` 绑定时间适配器，`hooks.py` 定义时间回调。`aura.py` 协调附着与提交，`gauges.py` 实现纯元素量转移，`reaction_effects.py` 复用调度器管理持续反应与造物，`serialization.py` 转换配置单位。公式集中在 `engine/reactions.py`。直接运行入口为 `scripts/run_battle.py`。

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

附着配置描述输入，`gauges.py::Aura` 维护敌人附着，`ElementalSystem` 协调 ICD 和准备/提交。普通技能未配置时使用 1U、150 帧、3 次命中，直接反应伤害默认 0U；共用组按角色隔离，普攻默认共用 `normal`，其它按动作键分组。自动反应通过既有 `ReactionEvent` 分发。角色新增 `reaction_capabilities/prepare_reaction_damage/on_reaction_damage/on_reaction_state` 可选 Hook；装备扩展原有 Hook 类，不另建注册或事件系统。接口说明见 [元素反应文档](docs/reactions.md)。

## 数据精度与当前边界

爱可菲后台攻击/复苏采用 58.5 帧周期并按累计时间取整；芙宁娜沙龙采用测量均值和固定传播延迟，未抽样位置/移动导致的时间扰动；丝柯克部分追击延迟采用暂定值。

沃雅妮莎的动画和命中帧、部分下落动作仍明确标为暂定值。沃雅妮莎技能冷却16秒、爆发冷却15秒、爆发能量60来自本地天赋参数；产球数据未查到，暂定为0，必须在进行充能结论前通过 `particle_count/particle_frame` 替换。暂定记录会进入 `assumptions`，不会伪装为测量结果。必要帧表缺失的动作会拒绝执行。自定义数据不修改内置数据。

本版默认单目标、敌人不死亡、不额外掉球、动作命中；单次动作可设 `hit=False`。不模拟体力、地形、位移、卡肉、多目标传播、环境与角色自身附着、护盾吸收、自伤扣血、配装优化或自动生成手法。反应产物视为位于有效范围，未实现角色的完整技能仍需另行接入。
