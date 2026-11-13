# 用户编排与按帧战斗

使用 Python 3.12。用户填写动作，`simulate_battle()` 按顺序执行；`validate_battle()` 在独立状态副本上运行相同的调度流程，返回错误列表。注册、Hook 和原有同步计算接口继续保留。

## 快速运行

```powershell
conda activate py312
python -m examples.battle
python -m gi_simulator.battle examples/battle.json --validate-only
python -m gi_simulator.battle examples/battle.json --output result.json --csv events.csv
```

`examples/battle.py` 包含零命、六命和混合命座三套两轮示例，使用高充能配置演示跨轮状态。示例不是配装或输出手法建议。命令行成功返回 0，战斗中止返回 1，配置或文件错误返回 2。`--seed 123` 指定随机种子；`--no-log` 关闭明细，不改变随机结果。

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
| `source`, `provisional` | 数据来源与是否为暂定值 |

后台伤害的命中帧也可通过它自己的动作键配置，例如 `furina.usher`。不修改周期参数时，增加连段总时长不会延长后台效果。技能产生的后台效果独立存在，取消前台动作不会删除已召唤的后台效果；`persist_hits=False` 撤销该动作剩余主命中及其尚未结算的收尾。

`total_frames` 只补末尾等待，不缩放内部任何事件。小于允许结束时刻时报告冲突指令；需要等尾伤，应显式增加等待。允许继续存在的攻击可以跨连段命中。`start_frame` 相对于当前连段起点；无连段时相对当前轮次起点。早于前一动作允许衔接时间直接报错，不自动向后挪动。`Repeat` 内部的显式起点以该重复组起点为参照。

`attack_speed={"skirk": 0.2}` 表示 20% 攻速加成，范围为 0–0.6。内置普通攻击的衔接/占用时间采用本地 gcsim 的攻速公式，内置命中帧保持其规则；自定义覆盖字段始终作为最终帧数使用，不再次修正。前序动作相关的起手修正也只作用于内置字段。

## 运行和结算顺序

事件队列按帧、优先级和插入顺序排序。同帧到期先执行，已安排的事件按稳定顺序处理完后再执行用户指令。刷新效果更换实例版本，旧到期任务不会误删新效果。多段动作使用同一套逐段伤害步骤，后台攻击可以插入其间；治疗按批次结算并通知全队 Hook。

施放只执行一次。装备施放触发位于动作开始；角色状态按 `effect_frame` 生效。每次命中动态读取当前属性与敌人状态；本次命中产生的后置增益从后续伤害起生效。当前已适配的机制使用动态面板；`snapshot=True` 会明确拒绝执行，扩展锁面板机制时须先提供对应属性快照适配，不能将其默认为动态计算。

普通能量默认满额，血量默认满额，特殊资源采用角色模型初始值。粒子按拾取时的前台、队伍人数、元素与充能效率分配；直接回能不会乘充能效率，已由旧机制应用的回能不会重复入账。冷却、能量或特殊资源不足立即停止并保留已执行结果；程序不会自动补等待。

概率机制与暴击使用每次运行独立的 `Random(seed)`，默认种子 0。`total_damage` 是实际抽样伤害，命中日志同时保留单击期望值。日志开关不改变抽样顺序。

自动反应范围为水、冰附着及衰减、附着冷却、冻结与冻结免疫目标，以及受支持钝击/下落攻击的碎冰。碎冰使用固定版本的等级基数、精通和物理抗性，不吃普通伤害加成或防御区。其它自动元素组合明确报错。当前目标使用聚合水冰附着，不模拟空间、韧性削减或部分冻结抗性。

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

`Rotation(repeat=2)` 重复流程；也可在 `rotations` 中分别填写首轮与后续轮次。跨轮保留当前血量、能量、冷却、增益、附着和后台效果。伤害在发生时计入正在执行的轮次，同时保留原始施放帧和指令路径。同帧先于新轮次指令处理的事件计入前一轮。最后一轮结束即停止，队列中的未来事件不自动延长战斗。

结果包含完成状态、错误和指令位置、总伤害、DPS、角色/技能伤害及占比、各轮统计、事件明细、最终状态和时序假设。明细含动作开始/结束/取消/结算、命中、治疗、生命、资源、反应、增益、召唤物及触发机制。CSV 的 `details` 是 JSON 字符串，便于保留各事件不同字段。最终状态用于检查结果，不是可直接恢复事件队列的存档。

```python
from pathlib import Path
from gi_simulator import BattleRequest, BattleResult
Path("request.json").write_text(request.model_dump_json(indent=2), encoding="utf-8")
restored = BattleRequest.model_validate_json(Path("request.json").read_text(encoding="utf-8"))
Path("result.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
assert BattleResult.model_validate_json(result.model_dump_json()) == result
Path("events.csv").write_text(result.to_csv(), encoding="utf-8-sig")
```

战斗配置序列化采用构造器输入单位，例如倍率 200、暴击率增益 20；与旧伤害结果中的比值输出区分。角色可写名字，或写 `{id, level, ascension, stats}`；导入 Enka 装备仍使用既有的转换接口，角色和武器/圣遗物分开配置。

实现位置：`battle/models.py` 配置与结果；`timing.py` 帧表及覆盖；`rotation.py` 纯连段展开；`runtime.py` 队列与共享结算；`adapters.py` 角色装备时序；`aura.py` 水冰衰减；`serialization.py` 配置单位；`__main__.py` 命令行。

## 数据精度与当前边界

帧表参照本地 gcsim 提交 `5dacbb4f0e27944a1409743342a7ad17998eae53`。爱可菲后台攻击/复苏采用 58.5 帧周期并按累计时间取整；芙宁娜沙龙采用测量均值和固定传播延迟，未抽样位置/移动导致的时间扰动；丝柯克部分追击延迟沿用 gcsim 本身的暂定值。

沃雅妮莎的动画和命中帧、部分下落动作仍明确标为暂定值。沃雅妮莎技能冷却16秒、爆发冷却15秒、爆发能量60来自本地天赋参数；产球尚无本地可追溯测量，暂定为0，必须在进行充能结论前通过 `particle_count/particle_frame` 替换。暂定记录会进入 `assumptions`，不会伪装为测量结果。必要帧表缺失的动作会拒绝执行。自定义数据不修改内置数据。

本版默认单目标、敌人不死亡、不额外掉球、动作命中；单次动作可设 `hit=False`。不模拟体力、地形、位移、卡肉、多目标空间、完整七元素反应、配装优化或自动生成手法。
