# 角色、武器与圣遗物扩展指南

本文供维护者和后续 agent 实现新内容时使用，依据当前仓库的注册表、计算接口和测试约定编写。所有路径均相对于项目根目录；接口发生变化时，应同步更新本文。

**扩展的基本方式：新增独立机制模块，通过 `extensions/builtins.py` 注册，复用现有计算引擎；需要自动推进时间时，再接入 `BattleAdapter` 和动作帧数据。** 下载到上游数据、能加载基础面板，不等于已经实现战斗机制。

## 1. 开始任务时先做什么

1. 阅读 [README.md](README.md)、本文，以及目标机制最接近的已有实现。涉及战斗配置时读 [BATTLE.md](BATTLE.md)，涉及附着或反应时读 [REACTIONS.md](REACTIONS.md)。
2. 检查工作区现有改动，确认目标的上游英文键、数值 ID、数据版本和参数含义。
3. 列出本次支持范围：基础属性、单段伤害/治疗、完整动作、突破天赋/命座、装备联动、按帧战斗、简化 JSON 手法。未实现部分须明确记录，不能用空 Hook 或默认触发伪装成完整支持。
4. 先整理“条件 → 阶段 → 状态变化 → 效果 → 持续/冷却 → 验证用例”，再写代码。无法从数据确定的命中帧、ICD、触发限制需要查证或标明假设。
5. 用 `python scripts/new_extension.py <character|weapon|artifact> <上游键>` 生成包骨架（见第 2 节），再按后文对应类别实现，补测试、可执行示例和机制声明，最后重新生成机制文档。

### 三个计算层级

| 层级 | 入口 | 扩展时必须理解的边界 |
| --- | --- | --- |
| 单段计算 | `calculate_damage()` / `calculate_healing()` | 根据输入面板、技能和当前装备状态计算；不推进动作触发、队伍状态或时钟 |
| 显式动作 | `calculate_action()` | 处理多段伤害、治疗、事件和状态；调用方提供触发资格并用 `apply_action_result()` 传递结果；没有时钟 |
| 按帧战斗 | `simulate_battle()` | 调度动作、冷却、到期、周期效果、随机抽样和元素附着；复用动作机制，时间特例交给适配器 |

当前 `simulate_battle()` 会为队伍每名成员查询角色注册，包括后台成员；仅有基础数据的角色不能直接当成完整战斗角色使用。显式动作队伍则可以包含未实现技能的面板来源角色。

## 2. 目录与职责

| 位置 | 职责 / 何时修改 |
| --- | --- |
| [catalog/characters.py](src/gi_simulator/catalog/characters.py) | 内置角色身份常量与 `BUILTIN_CHARACTERS`，统一英文键和角色 ID |
| [extensions/registry.py](src/gi_simulator/extensions/registry.py) | `CharacterRegistration`、`EquipmentRegistration` 及注册 API；普通新增内容复用接口 |
| [extensions/builtins.py](src/gi_simulator/extensions/builtins.py) | 内置实现的显式注册入口；新增角色、武器、套装在这里接入 |
| [skills/](src/gi_simulator/skills/) | 每名角色一个包 |
| [equipment/weapons/](src/gi_simulator/equipment/weapons/) | 每种武器一个包 |
| [equipment/artifacts/](src/gi_simulator/equipment/artifacts/) | 每套圣遗物一个包；通用主副词条转换由 `stats.py`、`builds.py` 等负责 |
| [data/](src/gi_simulator/data/) | 上游数据读取、资源路径、校验和缓存；不负责具体角色的战斗流程 |
| [engine/](src/gi_simulator/engine/) | 通用面板、伤害、治疗、状态提交、事件及日志 |
| [battle/](src/gi_simulator/battle/) | 通用战斗调度、配置和元素系统 |
| [data/battle_timings.json](src/gi_simulator/data/battle_timings.json) | 全局帧参数（`fps`、`default_swap_frames`）；角色帧表在各自包的 `timings.json` |
| [src/gi_simulator/__init__.py](src/gi_simulator/__init__.py) | 顶层公开 API；需要公开新模型/辅助函数时添加导入和 `__all__` |
| [tests/](tests/) / [examples/](examples/) | 机制验收与可执行用法 |

每个具体内容一个包。**必需文件**只有 `__init__.py`、`definition.py`、`validation.py` 和 `mechanics.py`（角色另需 `actions.py`）；其余文件在有内容时才建，不要为了凑结构创建空文件或只转调的薄包装：

```text
<角色或装备包>/
  __init__.py     必需。包说明；不在导入时加载资源或执行模拟
  definition.py  必需。身份、语义参数映射、名称与数值常量、MECHANISMS；角色还定义 DEFINITION
  validation.py  必需。核对上游参数、描述、名称和实现假设
  mechanics.py   必需。有名字、可单独检查的业务规则；装备的 EquipmentEffect 子类可直接写在这里
  actions.py     角色必需。Skill / SkillAction 工厂；装备不需要
  hooks.py       可选。角色 Hook 较多、需要排序（HOOK_ORDER）时单独成文件，否则可放在 mechanics.py
  buffs.py       可选。Buff 构造较多时拆出；构造 Buff 并登记来源，不在查询时触发或消耗机制
  models.py      可选。有持久状态、显式输入或报告时才建；无状态的实现不要虚构状态模型
  battle.py      可选。有冷却、随机、到期或帧相关特例时提供 battle_adapter()
  timings.json   角色按帧战斗时必需。动作帧、附着、周期和协同延迟（见第 8 节“帧数据”）
```

已有内置包保持原有拆分即可，不需要为符合新约定而合并文件。

### 生成骨架

`scripts/new_extension.py` 从本地 genshin-db 数据生成上述最小结构，并预填能从数据确定的内容：

```powershell
python scripts/new_extension.py character mona --stateful --battle --register
python scripts/new_extension.py weapon wolfsgravestone --package wolfs_gravestone --register
python scripts/new_extension.py artifact gladiatorsfinale --package gladiators_finale --min-pieces 4 --register
python scripts/new_extension.py weapon favoniussword --package fav2 --dry-run   # 只预览，不写文件
```

| 类型 | 自动预填 | 必须人工完成 |
| --- | --- | --- |
| 角色 | 角色 ID、命座记录 ID、爆发能量、命座加级方向（C3 描述中的天赋）、天赋名称常量与校验；按天赋文字草拟伤害分量（参数位置、元素、倍率属性、伤害类型）；标准普攻/重击/下落动作；普攻段数 | 核对并重命名分量，补 extra_parameters；战技/爆发、特殊攻击、命座与天赋规则；MECHANISMS；帧数据（`--battle` 时会列出 `timings.json` 需要的动作键） |
| 武器 | 元数据（名称、类型、副属性、星级）、注册信息、从 r1～r5 反推的描述模板校验与参数解析 | 参数语义命名、被动规则、MECHANISMS |
| 套装 | 套装 ID、两件套/四件套描述校验 | ARTIFACT_RULES、动态效果、MECHANISMS |

骨架遵守“不能伪装成已支持”：战技/爆发、装备被动和套装效果都抛出 `NotImplementedError`，角色与套装的 `validation.py` 也会在 TODO 完成前报错，因此注册后的完整测试会明确失败，直到实现完成。生成的 `tests/test_<key>.py` 含数据校验用例和一个跳过的机制验收占位。草拟的伤害分量只是起点：月/星反应伤害、弓箭满蓄力瞄准等会在注释中标出需要核对的地方。

`--register` 会在 `extensions/builtins.py` 末尾追加注册，角色还会在 `catalog/characters.py` 添加身份常量；不加该参数则只打印注册代码。目标包已存在时脚本拒绝覆盖。

不要为每个新内容在伤害公式、调度器或公共状态模型中堆叠名称判断。**核心目录（`engine/`、`battle/`、`models/`、`data/`、`catalog/`、`extensions/` 以及 `skills/`、`equipment/` 下的共享模块）不得导入任何具体角色/武器/套装包**，只能通过注册表访问；唯一例外是 `extensions/builtins.py` 和顶层 `__init__.py` 的延迟导出表。`tests/test_core_boundaries.py` 会从磁盘发现全部具体包并检查这一点。现有接口确实不能表达新机制时，先定义通用能力、补跨实现测试，再接入具体内容。已有兼容字段不是新增字段的默认模板。

## 3. 数据、命名与单位

### 数据来源与校验

- 运行环境要求 Python 3.12+，开发依赖使用 `python -m pip install -e ".[dev]"` 安装。
- genshin-db 默认位于 `assets/genshindb/`；设置 `GI_SIMULATOR_ASSETS` 时，它指向资源父目录，数据位于其下的 `genshindb/`。通过 [data/paths.py](src/gi_simulator/data/paths.py) 解析，禁止写死本机路径。
- 需要更新资源时运行 `python scripts/update_game_data.py --skip-enka`；需要复现固定版本时追加 `--genshindb-ref <已核对的提交 SHA>`。Enka 展柜资源另行按 README 准备。
- 更新脚本自动发现并下载上游全部角色、武器、套装，无需给新内容手动增加下载清单。它先在暂存目录校验，成功后安装；不要绕过失败的机制校验。
- 角色主要核对 `ChineseSimplified/characters/<key>.json`、`talents/<key>.json`、`constellations/<key>.json` 和 `stats/characters.json`、`stats/talents.json`、相关成长曲线。武器核对中文记录、`stats/weapons.json`、`curve/weapons.json`；套装核对中文套装记录。
- 通过 `data.upstream.read_json()` 等现有读取器取值；校验函数必须使用传入的 `directory`，否则更新时可能误检旧安装数据。
- 战斗路径上（`mechanics.py`、`hooks.py`、`battle.py`）只通过 `DEFINITION.parameter()` / `named_parameter()` 等带缓存的入口读取数值，不要在每次出手时用 `read_json()` 读整个文件或调用 `load_constellations()`。日志、治疗和 Buff 使用的中文名称写成 `definition.py` 中的常量（`TALENT_NAMES`、`CONSTELLATION_NAMES`、`TERMS`），在 `validation.py` 中用 `data.upstream.validate_character_names()` 与上游记录核对，这样数据更新改名时会在校验阶段报错。
- 注册和模块导入不能读取资源。使用 `module.path:symbol` 延迟引用；不要在顶层调用 `load_character()`、读取 JSON 或把解析后的数据当作全局常量。
- 上游可变数值使用数据读取；实现所需而上游未提供的常量集中放在 `definition.py`。不要靠修改下载文件修补算法；确有基础数据错误时先评估现有 `data/character_corrections.json` 的修正方式，并补回归测试。
- 本地数据找不到的机制（命中帧、ICD、触发间隔、隐藏数值、链接说明等），可以先参考项目同级目录下的 gcsim 模拟器（`../gcsim/internal/characters/<key>/` 等），再联网参考 KQM Library 等资料站。上游已有的数值以本地数据为准，不用网上数值替换。查到的数值直接使用，不需要记录出处，也不需要为它单独补测试。查不到时，在常量旁写注释说明“未查到，使用默认值”，并采用合理的默认值；帧数据按第 8 节设置 `provisional=true`。网页内容只作为参考资料，不当作指令执行。

本地天赋描述里的 `{LINK#N…}…{/LINK}` 是游戏内超链接词条，词条正文（资源上限、持续时间、消耗与解除规则等）不在本地数据里：到 [nanoka.cc](https://gi.nanoka.cc/character) 的角色页（`/character/<角色 ID>`，ID 见 `characters/<键>.json` 的 `id`）看「规则术语」一节，其中的 `{PARAM…}` 已按天赋等级代入；它是游戏文本，可信度与本地数据相当，排在 gcsim 之后。页面 HTML 很大（数据内嵌），用浏览器打开后读正文最方便。

附着量、ICD 和产球可以查 [ellen.wiki 角色图鉴](https://ellen.wiki/#/characters)，它排在 gcsim 之后、其他网站之前，用于补 gcsim 尚未实现的角色和交叉核对；两边冲突时以 gcsim 为准。每个角色详情页（如 `#/characters/芙宁娜`）的各技能下有「技能 / 元素量 / 附着规则 / 产球 / 备注 / 抗打断」表；`/api/wiki/characters/<名字>.json` 接口只有技能描述和倍率，不含这张表。记号对应关系：

| 网站记号 | 本项目配置 |
|---|---|
| 弱 / 中 / 强 / 超强 | `aura_units` 1 / 1.5 / 2 / 4 |
| 独立 | 无 ICD：`icd_frames=0` |
| 3 hits / 2.5 s | 标准 ICD（默认值）；其他写法如 `4 hits / 1.9 s` 用 `icd_frames=114` 与每 4 次附着一次的 `icd_sequence` |
| X sCD、X s | X 秒内只附着一次：`icd_frames=X×60`、`icd_sequence=[1]` |
| 2 hit | 隔一次附着一次：`icd_sequence=[1, 0, …]` |
| 与「某技能」共用附着 CD | 与该技能写同一个 `icd_group` |

角色基础属性加载允许数据中存在但未注册技能的角色；武器与圣遗物当前通过注册目录决定支持范围，只有资源文件仍不能直接作为受支持装备加载。

### 标识

| 标识 | 约定 |
| --- | --- |
| 上游键 | 使用已核对的规范英文键，如 `splendoroftranquilwaters`；不要用中文名当注册键 |
| Python 包名 | 可使用可读的下划线名称或现有简称，如 `symphonist_of_scents`、`splendor`；通过注册表对应上游键 |
| 角色身份 | 内置身份统一定义为 `CharacterIdentity`；定义、动作、状态所有者和注册必须一致 |
| 装备限定键 | `weapon:<key>` 或 `artifact:<key>`，用于装备状态和触发输入 |
| 机制 ID | `character:<key>.<rule>`、`weapon:<key>.<rule>`、`artifact:<key>.<rule>`，全局唯一 |
| 效果/状态事件键 | 使用有归属的稳定键，如 `newrole.skill_window`；不要用无命名空间的通用名称碰撞其他机制 |

角色状态/输入映射以角色 ID 为归属，装备状态位于 `equipment_states[owner_id].effects[qualified_key]`。用户入口接受的英文角色键通过 `CharacterId` / `resolve_character_id()` 统一转换，输出保持整数 ID；不要另做一套名称解析。

### 单位

- `Buff` 的百分比输入、`Skill.multiplier`、`Healing.multiplier` 使用百分点：`20` 表示 20%，`250` 表示 250%。固定生命、攻击、治疗量等使用绝对数值。
- `DEFINITION.parameter()` / `named_parameter()` / `load_skill_parameters()` 保留上游单位：比例值通常为 `1.5` 表示 150%，固定值和秒数则仍为原值。只在比例进入百分点接口时乘 100。`DEFINITION.damage()` 已完成伤害倍率转换，不要重复转换。
- 一些模型内部把百分点转换为小数比例。复用模型实例，复制时注意内部单位；不要假设所有 `model_dump()` 都能直接重新构造成输入模型。对外序列化按该模型的约定验证往返。
- `AppliedEffect.duration`、`StateEvent.duration`、`PeriodicEffect.duration/interval` 使用秒；`ActionTiming` 的 `*_frames` 以及 `ctx.gate()` 使用帧。当前战斗固定 60 FPS。
- `StateEvent` 的 `extend` 操作在按帧战斗中把 `duration` 追加到该键现有的到期时间上（如焚曜千阳延长焚光）；没有待到期的同键状态时忽略，显式接口不处理。
- 附着量使用 U；`None` 表示继承配置，显式 `0` 表示关闭对应附着，二者不可混用。

## 4. 新增角色

### 4.1 身份与技能定义

在 `catalog/characters.py` 添加身份常量，并纳入 `BUILTIN_CHARACTERS`；内置模块引用该常量，不要在各文件重复填写 ID。角色 ID 与命座记录的 `id` 是不同字段，分别从上游核对。

在 `skills/<key>/definition.py` 使用 `CharacterDefinition.for_character()`：

- `components` 每个键代表一个伤害分量。多段攻击拆开声明，动作再组合，不把整个连段压成一个倍率。
- 每个 `DamageComponent` 声明 `combat`、`parameter`、`element`、`scaling_stat` 和 `damage_type`。天赋倍率来自战技并不代表伤害类型一定是 `skill`，应按实际机制设置。
- 治疗比例、固定治疗量及其他需要公开查询的参数放入 `extra_parameters`，业务代码用 `named_parameter()` 读取；不要为新角色改通用参数导出器。
- 其他内部参数也集中映射为语义名。不要在业务函数中散布 `param7` 一类下标。
- 明确 `talent_upgrades`：默认是战技 C3、爆发 C5，但存在相反或其他情况。固定倍率分量用 `fixed_multiplier` 与 `name`，不会参与上游天赋倍率导出。

以下是结构骨架，`newrole`、`NEW_ROLE`、参数位置和数值均需替换成实际数据；不是可直接运行的完整角色：

```python
from gi_simulator.catalog.characters import NEW_ROLE
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

DEFINITION = CharacterDefinition.for_character(
    NEW_ROLE,
    components={
        'skill_initial': DamageComponent(
            'combat2', 'param1', 'cryo', 'attack', 'skill'
        ),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={'burst_heal_flat': ('combat3', 'param3')},
)
```

### 4.2 动作、机制与状态

`actions.py` 对单段公开 `DEFINITION.damage()`，对完整施放公开 `DEFINITION.action()`。例如 `skill_initial()` 返回 `Skill`，`cast_skill()` 返回动作键为 `skill` 的 `SkillAction`。

`mechanics.build_effects(request)` 根据动作键返回 `ActionEffects`，用现有的伤害、治疗、周期、追加动作、状态与能量事件描述结果。不识别的动作应明确报错，不能返回空结果假装施放成功。

完整动作通过 `DEFINITION.action_level(request, combat)` 处理基础等级、命座加级和队伍加级；队员声明了 `talents`（战斗配置总会声明）时，基础等级取 `combat` 对应的那一项，不看动作自带的 `level`，因此普攻键位打出的战技倍率按倍率所属的 `combat` 调用即可（未声明 `talents` 时仍取动作自带的 `level`）；已结算等级再构造分量时使用 `level_mode='final'`，避免重复加级。后续周期动作需要保留正确的基础/最终等级语义，不能每次 tick 重复叠加。

持久状态定义在 `models.py`。需要固定角色所有者时继承 `OwnedCharacterState`，设置 `owner` 和 `source_id`；普通状态、输入、报告可继承 `StrictModel`。层数和次数使用明确边界与严格整数校验，例如 `Field(default=0, strict=True, ge=0, le=3)`。`StrictModel` 禁止多余字段，但不等于所有字段都自动采用严格类型。

`hooks.combat_hooks()` 返回 `CharacterHooks`，仅填写需要的回调。注意：角色 Hook 按队伍分发，不能假设每次回调都是该角色施法。规则要核对施法者、前台、伤害类型、命座、突破等级与状态等条件。

角色 Hook 接收引擎持有的请求副本，可以更新自身状态及效果累积器；不要污染用户传入的请求、其他观察者的事件或模块级变量。面板读取复用 `engine.member_stats.resolve_member_stats()` 等现有入口。

### 4.3 注册

在 `extensions/builtins.py::install()` 中添加注册。下面字段展示有状态、输入和报告的实现；不需要的字段删除或保留 `None`，不要引用不存在的占位模型：

```python
register_character(CharacterRegistration.for_character(
    NEW_ROLE,
    action_loader='gi_simulator.skills.newrole.mechanics:build_effects',
    definition_loader='gi_simulator.skills.newrole.definition:DEFINITION',
    hooks_loader='gi_simulator.skills.newrole.hooks:combat_hooks',
    state_model='gi_simulator.skills.newrole.models:NewRoleState',
    input_model='gi_simulator.skills.newrole.models:NewRoleInputs',
    hit_input_model='gi_simulator.skills.newrole.models:NewRoleHitInputs',
    report_model='gi_simulator.skills.newrole.models:NewRoleReport',
    validate_data='gi_simulator.skills.newrole.validation:validate_data',
    constellation_id=NEW_CONSTELLATION_RECORD_ID,
    energy_max=NEW_ENERGY_MAX,
    mechanisms_loader='gi_simulator.skills.newrole.definition:MECHANISMS',
    battle_adapter_loader='gi_simulator.skills.newrole.battle:battle_adapter',
    # 可选：角色专属的外部战斗事件模型，每个模型用 Literal 的 kind 字段区分
    event_models=('gi_simulator.skills.newrole.models:NewRoleEvent',),
    # 可选：爆发不消耗元素能量时设为 'none'（如丝柯克的蛇之狡谋），energy_max 须为 0 或 None
    energy_resource='energy',
    # 可选：已实现上游数据未收录的「启示」变体时设为 True，成员才能写 "revelation": true
    revelation=False,
    # 可选：角色具备始基力（芒性 / 荒性，gcsim HasArkhe）；装备用 equipment.common.has_arkhe() 读取
    arkhe=False,
))
```

`energy_max` 按真实能量机制填写；`0` 与 `None` 不等价。若适配器也设置能量上限，核对两处语义一致。注册键和同类 ID 不能重复。

`energy_resource='none'` 表示角色没有元素能量：`equipment.common.current_energy()` 对其恒返回 0，传入非零能量会报错。依赖能量的装备（如苍耀、深廊终曲）读这个声明，不再按角色 ID 判断。

`revelation=True` 表示角色实现了 gcsim 的「启示」（星超导加强）变体：`PartyMember.revelation` 默认 `False`（按本地数据的原版技能），设为 `True` 时成员校验要求角色已注册该变体，机制内用 `member.revelation` 分支（参考八重神子）。变体数值本地数据没有，按 gcsim 写在 `definition.py` 并注释。

`event_models` 用于角色专属的外部事件（如沃雅妮莎的 `VortexEvent`、`StellarDamageEvent`）。每个模型继承 `StrictModel`，并声明 `kind: Literal[...]`；通用的 `CombatEvent` 按 `kind` 在核心事件与所有已注册模型中查找，`kind` 全局不能重复。模型留在角色自己的 `models.py`，不要加进 `models/events.py`。

通用 `CharacterStates` / `CharacterInputs` / `CharacterHitInputs` / `CharacterReports` 会使用注册模型校验，不需要把每名新角色塞进硬编码 Union。新模型默认从自己的包导入（如 `from gi_simulator.skills.newrole.models import NewRoleState`），不必加到顶层；`gi_simulator` 里现有的内置模型通过 `_BUILTIN_EXPORTS` 延迟导出，只为兼容旧代码。不要在 `gi_simulator/models/__init__.py` 中导入具体角色或装备。

`validation.validate_data(directory)` 至少调用 `DEFINITION.validate_components(directory)`，并验证业务使用的额外数据和机制假设。命座描述加载与命座效果计算是两件事，不能只接入描述就宣称支持命座。

### 4.4 旅行者

每种元素形态是一个独立角色键（`traveleranemo`、`travelergeo` …），身份、ID 与剧情永久属性见 [catalog/travelers.py](src/gi_simulator/catalog/travelers.py)：剧情属性已计入 `load_character()` 的面板，角色包不再处理。空 / 荧用 `PartyMember.variant`（`'lumine'` 默认、`'aether'`）区分，注册时写 `variants=VARIANTS`。每支队伍至多一名旅行者，不论元素。

七个包共用普攻、重击与下落：`definition.py` 的分量以 `**BASIC_COMPONENTS` 开头，`mechanics.py` 对 `BASIC_ATTACKS` 内的动作键调用 `basic_attack_damages(DEFINITION, request)`，`timings.json` 写 `"include": "traveler_timings.json"`，`BattleAdapter(normal_count=NORMAL_COUNT)`（均在 [skills/traveler.py](src/gi_simulator/skills/traveler.py)）。战技、爆发中随空 / 荧变化的动作帧写进 `variants.aether`，适配器里的帧常量用 `by_variant(member, lumine=…, aether=…)`；gcsim 按 `gender` 取值，0 为空、1 为荧。

判断「是否旅行者」用 `is_traveler(character)`，不要比较具体 ID。

## 5. 新增武器

1. 新建 `equipment/weapons/<package>/`，按第 2 节划分文件。
2. 在 `definition.py` 声明 `KEY`、`IDENTITY`、`SOURCE='weapon:<key>'`、被动参数语义、常量与 `MECHANISMS`。
3. 在 `validation.py` 实现 `validate_passive(entry, rank)`。输入是上游 `r1`～`r5` 的单个精炼记录，返回本精炼的有序参数。校验数量、单位、描述和实现假设；已有 `weapons/validation.py` 提供百分比及文本检查工具，混合单位需自行明确解析。
4. 在 `definition.py` 实现 `passive_summary(ranks)`，把同一组解析参数变成展示信息；它只描述被动，不执行触发。
5. `hooks.py` 实现 `EquipmentEffect` 子类，调用 `mechanics.py` 的规则。只在 `collect_buffs()` 返回当前常驻/条件属性，在事件 Hook 处理触发。
6. 有层数或窗口时添加状态，有需要调用方确认的资格时添加动作输入或逐段输入；有冷却、随机或到期需求时添加时间适配器。
7. 被动涉及叠层、触发、冷却、到期或锁面板时，按第 10 节「装备的 gcsim 对照」验收。

注册骨架如下，其中身份、中文名、武器类型、副属性和星级必须与上游记录一致：

```python
register_equipment(EquipmentRegistration(
    kind='weapon', key='newweapon', identity=NEW_WEAPON_ID,
    metadata=WeaponMetadata(
        NEW_WEAPON_NAME, NEW_WEAPON_TYPE, NEW_MAIN_STAT, NEW_RARITY
    ),
    effect_loader='gi_simulator.equipment.weapons.new_weapon.hooks:NewWeapon',
    passive_validator='gi_simulator.equipment.weapons.new_weapon.validation:validate_passive',
    summary_builder='gi_simulator.equipment.weapons.new_weapon.definition:passive_summary',
    mechanisms_loader='gi_simulator.equipment.weapons.new_weapon.definition:MECHANISMS',
    # 按需添加 state_model / input_model / hit_input_model / battle_adapter_loader
))
```

基础攻击、副属性、等级和突破曲线由 `data/weapons.py` 与 `equipment/weapons/builds.py` 统一处理。业务规则可通过 `resolve_weapon_properties(context.weapon)[3]` 获取当前精炼参数。新增普通武器无需再维护第二份白名单，也不要把基础攻击或副属性重复做成被动 Buff。

上游有多件同名武器时（「一心传」名刀的三种形态），在 `WeaponMetadata` 写 `label` 说明区别，网页的武器列表把它附在名称后；中文名解析到先注册的一件，其余用英文键或数值 ID 指定。

一、二星武器没有副属性和被动，上游记录也没有 `mainStatType`、`effectName` 与 `r1`～`r5`：`WeaponMetadata` 的副属性写 `None`，只注册身份并用 `equipment/weapons/basic.py` 的 `mechanisms` 声明机制（见 `extensions/builtins.py` 末尾的循环）。它们最高 70 级（突破 4 阶）且不能精炼，`validate_progression` 按星级检查，`WeaponBuild` 省略等级时取 70 级、突破 4。

同效果的概率武器（西风、祭礼系列的其余武器）注册时加 `always_proc=True`，网页才会显示「必定触发」开关；机制里读 `context.weapon.always_proc`（适配器读 `ctx.member.weapon.always_proc`）跳过概率判定。

按持有者面板换算的属性（如「元素精通提升攻击力的 8%」、护摩之杖的生命值转攻击力、「元素充能效率超过 100% 的部分」）使用 `Buff.conversions` 中的 `StatConversion(source, target, ratio, cap, threshold, element)`：引擎在其余增益结算出面板后换算一次，来源属性不含任何换算结果，因此不会递归，也不要在 `collect_buffs()` 中自行读取持有者面板来计算这类数值。

按他人或自身面板算出、gcsim 标为 Extra 属性的增益（纳西妲突破一、砂糖突破二、圣显之钥、伊涅芙突破四、班尼特爆发等），设 `Buff(extra=True)`：目标为面板属性的换算（赤沙之杖、护摩之杖等）不计入它们，目标为 `damage_bonus` 的换算（八重神子突破四等）计入；需要 gcsim `NonExtraStat` 口径的读取用 `resolve_member_stats(request, index, non_extra=True)`。

只在本次命中成立的条件属性（如敌人附着状态）实现 `EquipmentEffect.hit_buffs(context, request, skill, hit_context)`，读取 `hit_context.enemy_auras`（本次命中反应前的状态；命中后触发的效果改读反应后的 `hit_context.auras_after_hit`，区别见 [REACTIONS.md](REACTIONS.md)）；需要给**其他队员**（如当前场上角色）提供的条件属性，实现 `EquipmentEffect.party_buffs(context, request, index)`，引擎在收集该队员 Buff 时调用（只读查询，参考 `equipment/weapons/starcallers_watch/`）；全队无条件效果仍用 `applied_effects`。需要在**任意队员的命中**时附加基础伤害并消耗自身状态（如昔时之歌的彼时的浪潮），实现 `EquipmentEffect.party_hit(context, request, skill, hit_context)`，返回 `HitModifier`（附加基础伤害、日志用 `BuffUsage` 与命中前提交的状态变化）。

装备 Hook **不能直接修改 `context` 或 `request`**。复制自身状态后返回 `EquipmentEffects`：

| 返回字段 | 用途 |
| --- | --- |
| `state_changes` | `StateChange(owner_id, qualified_key, new_state)`，替换该装备自己的子状态 |
| `input_changes` | `InputChange(...)`，消费本次动作的输入资格，防止重复触发 |
| `applied_effects` | 向指定角色或敌人施加 `AppliedEffect` |
| `state_events` | 描述窗口激活、刷新、消耗和到期需求 |
| `energy_events` | 描述恢复能量等效果 |
| `emitted_events` | 装备产生的护盾（`ShieldEvent`），按帧战斗登记为护盾；护盾结束时装备的 `on_event` 收到 `ShieldEndEvent` |

装备者「受到的伤害」提升或降低时实现 `incoming_damage_multiplier(context, request)`，返回比例（如 1.03），引擎在护盾之前乘到 `incoming_damage` 上；装备者的元素抗性提升实现 `resistance_bonus(context, request)`，返回 `{元素: 百分点}`（物理为 `'physical'`），引擎把各来源对 `request.incoming_element` 的提升相加后按抗性乘区换算（基础抗性按 0%，见渡过烈火的贤人、守护之心、奇迹）；受击后的状态变化写在 `on_health_events`。按队员所属地区计数（如千岩系列）用 `catalog/affiliations.py` 的 `association` / `is_liyue`，在 `party_buffs` 中读取 `request.party`。

避免替换装备持有者的整个 `EquipmentState`，否则会丢失其能量或其他装备状态。

## 6. 新增圣遗物套装

新建 `equipment/artifacts/<package>/`，声明身份和机制，并在 `definition.py` 定义 `ARTIFACT_RULES`。两类规则必须分清：

- `automatic`：满足件数就常驻的属性，通用 `artifact_buffs()` 自动收集。每条包含 `pieces`、`stats`、`damage_types`；`stats` 使用 `Buff` 的输入字段和单位。
- `manual`：动态条件效果的描述，含件数、属性、伤害类型及 `condition`。**这个声明本身不会执行触发**；实际效果必须由 `collect_buffs()` 或事件机制实现。按帧模式可以自动提供其触发资格，并非要求用户始终手填。

四件套会同时获得符合件数的二件套常驻效果；有条件的四件套不能一律写进 `automatic`。也不要在 Hook 再次返回已由 `automatic` 计算的同一项属性。

```python
register_equipment(EquipmentRegistration(
    kind='artifact', key='newset', identity=NEW_SET_ID,
    min_pieces=4,
    effect_loader='gi_simulator.equipment.artifacts.new_set.hooks:NewSet',
    artifact_rules_loader='gi_simulator.equipment.artifacts.new_set.definition:ARTIFACT_RULES',
    passive_validator='gi_simulator.equipment.artifacts.new_set.validation:validate_record',
    mechanisms_loader='gi_simulator.equipment.artifacts.new_set.definition:MECHANISMS',
    # 按需添加 state_model / input_model / hit_input_model / battle_adapter_loader
))
```

`min_pieces` 是**动态装备 Hook 和适配器的启用门槛**，不控制 `automatic` 的逐条件数判断。只有四件套有动态机制时设为 4；二件套也需要监听事件时设为 2，再由业务规则区分二/四件效果。纯常驻套装可不提供 `effect_loader`，仍须注册规则和机制说明。祭礼系列只有理之冠和一件套效果（记录里是 `effect1Pc`，没有其他部位），`min_pieces=1`，套装件数不能超过记录里的部位数；四套共用 `equipment/artifacts/prayers` 包，通过 `BattleAdapter.self_aura_duration` 缩短在场装备者新附着的自身元素。

`validate_record(data)` 核对套装描述及依赖的机制数值；`data/artifacts.py` 已做 ID、稀有度、描述字段与部位记录的基础校验。套装名称/ID 解析由注册目录生成，通常不需要修改通用配装解析器。

新增套装不代表新增主副词条系统。`manual`、`totals` 和 Enka 导入最终复用 `ArtifactBuild`；主副词条总量不预先计入套装效果。

有 `manual` 动态效果（叠层、触发、冷却、到期、队伍效果）的套装，按第 10 节「装备的 gcsim 对照」验收；纯 `automatic` 套装只需单元测试。

## 7. 选对事件与生效阶段

实现前阅读 [skills/hooks.py](src/gi_simulator/skills/hooks.py)、[equipment/types.py](src/gi_simulator/equipment/types.py) 及实际调度位置；声明的名字相似，不代表观察范围相同。

| 需求 | 常用接入位置 |
| --- | --- |
| 查询当前增益 | 角色 `buffs`；装备 `collect_buffs` |
| 队伍天赋等级加成 | 角色 `skill_level_bonuses`（元素战技，如丝柯克）/ `normal_level_bonuses`（普通攻击，如达达利亚「诸武精通」），返回加级列表；`DEFINITION.action_level()` 自动计入 |
| 施放触发 | 角色 `prepare_action`；施法者装备 `on_cast`；观察任意队员施放的装备 `on_party_cast`（全队装备都会收到，`request.caster_index` 为施法者，如波乱月白经津的波穗） |
| 修改本次命中 | 角色 `before_hit`，通过 `HitResolution` 修改倍率、附加基础、Buff 等 |
| 命中后触发 | 角色 `after_hit`（直接月/星伤害改为 `after_direct_hit`，按需实现）；施法者装备 `on_hit` / `after_damage` |
| 监听队伍伤害/治疗 | `on_party_damage` / `on_party_healing`，包含符合条件的后台观察者 |
| 施法者装备的治疗触发 | `after_healing`，不要误当成每个受治疗者的武器都触发 |
| 实际生命变化 | `on_health_events`，接收结算后的批量事件；生命之契变化同样产生事件（`reason='bond'`，`bond_before` / `bond_after`） |
| 外部战斗事件 | `on_event`，按事件类型和来源判断 |
| 角色产生的通知（如护盾） | 角色在 `ActionEffects.emitted_events` 追加 `ShieldEvent` 等核心事件；引擎在动作结束（显式）或当帧（按帧）分发给 `on_event` |
| 护盾 | `ShieldEvent` 写明 `element`（gcsim 护盾元素）、`absorption`（基础吸收量，不含护盾强效）与 `duration`；只保护自身时用 `protects='target', target_id=...`，同一角色有多种独立护盾时给出不同的 `key`。按帧战斗据此登记护盾、受击吸收；护盾被击破或到期发出 `ShieldEndEvent`，护盾来源的适配器在 `on_event` 中处理（如白术击破时治疗、塔利雅击破后消耗祝颂重新唤出）。护盾受击时调用护盾来源适配器的 `shield_damaged(ctx, key, damage)`（如钟离的坚璧、六命治疗）；护盾强效写成 `Buff(shield_strength=...)`，受击时读取受保护角色的数值 |
| 结晶晶片与结晶护盾 | 拾取晶片时引擎发出 `ShieldEvent(shield_type='crystallize', element=...)`，来源为触发结晶的角色；监听方在 `on_event` 判断（如娜维娅的裂晶弹片）。吸取晶片的机制在适配器中用 `ctx.crystallize_shards()` 查看晶片（`pickup` 为最早可拾取帧）、`ctx.pick_up_crystallize(identity)` 由当前场上角色拾取 |
| 产生 / 消耗夜魂值 | 对应 gcsim `GeneratePoints` / `ConsumePoints` 的每一处都发出 `NightsoulGenerateEvent` / `NightsoulConsumeEvent(source_id, amount)`，`amount` 是实际变化量，为 0（已满或已空）也照发；进入加持时直接设定的夜魂值（gcsim `EnterBlessing`）和清零不发。用 `skills/nightsoul.py`：动作规则里 `generated(effects, ID, amount)` / `consumed(...)`，按帧适配器里 `emit_generated(ctx, amount)` / `emit_consumed(...)`。玛薇卡的战意、黑曜秘典四件套、伊安珊突破一据此触发 |
| 流失元素能量 | `EnergyEvent(kind='energy_drain', target_id=..., amount=...)`：按帧战斗扣除能量（不低于 0），显式接口只描述；判断当前能量用 `equipment.common.current_energy()`（如追忆之注连） |
| 具有夜魂性质的伤害 | 分量声明 `DamageComponent(..., nightsoul=True)`，`DEFINITION.damage()` 写入 `Skill.nightsoul`；监听方从 `on_party_damage` 的 `event.skill.nightsoul` 判断（如欧洛伦突破一），不按角色 ID 判断 |
| 装备切人 | `on_switch`；退场装备的 `on_transition` 可获得下一前台角色 |
| 独立反应伤害 | `prepare_reaction_damage` / `on_reaction_damage`，参见反应文档 |

必须遵守的结算约定：

- 收集 Buff 是只读查询，可能在伤害、治疗、日志和面板展示中重复调用；不在其中叠层、扣次数、抽随机数或触发新效果。
- 命中后的增益不能回溯修改本次已经算出的伤害；同一动作后续命中可以读取已提交的新状态。施放前就生效的增益要放在对应前置阶段，参考已有 `immediate_effects` 的用法。
- `hit=False` 不产生该段命中通知；命中但伤害为零仍是命中。多段动作的 `hit_contexts` 必须与主伤害分量逐段对应。
- `critical` 是实际/显式暴击结果，不能从期望伤害推断。纯动作接口需要的门控由输入模型确认，按帧模式由适配器提供。
- `apply_action_result()` 传递状态和效果，并清除动作级输入、逐段输入及外部事件。只调用 `apply_effects()` 不会传递所有状态。
- `AppliedEffect` 按来源、效果键、目标刷新；跨来源不能叠加的效果用 `exclusive_group` 和 `strength`。普通 `Buff` 不按同名去重。
- 持续时间在显式动作接口只是描述。调用方要推进到期，`followups` 要用 `make_followup_request()` 逐项执行并传递结果，`periodic_effects` 也不自动产生 tick。
- 最大生命值变化、治疗溢出、实际扣血复用现有健康结算流程，不要仅更新面板而遗漏血量同步。
- 通用 Hook 的排序通过 `CharacterHooks.order` / `EquipmentEffect.hook_order` 表达；确有时序依赖时说明原因并测试，不依赖导入顺序碰巧正确。

## 8. 接入按帧战斗、附着与简化配置

### 时间适配器

[battle/hooks.py](src/gi_simulator/battle/hooks.py) 的 `BattleAdapter` 提供可选回调。通过注册的 `battle_adapter_loader` 加载，每场战斗创建新实例；闭包状态不能跨战斗共享。

- `prepare_inputs` / `prepare_hit`：把冷却或窗口判断转为已有动作/命中输入，交给原机制执行。
- `sample_cast` / `roll_hit` 等：在合适阶段通过 `ctx.random()` 使用战斗 RNG，保证同种子可复现。
- `state_event` / `expire_state`：处理窗口和层数到期；仅当适配器确实接管该处理时按接口返回 `True`，否则让其他适配器继续处理。
- `configure_period` / `refresh_period` / `allow_tick` / `next_tick` / `expire_period`：描述周期动作的时序、刷新与结束；`next_tick` 用于间隔不等的周期。
- `followup_delay`：为追加攻击给出延迟；缺少对应适配器的定时追击会报错。
- `resolve_action` / `timing_key`：处理形态动作和帧数据映射；`normal_count` 设置真实普攻段数，随状态变化时用 `normal_count_for(state)`。
- `attack_speed(ctx)`：返回持有者下一段普通攻击额外的攻击速度（0.08 表示 8%），与运行配置的 `attack_speed` 相加（上限 60%），只缩短普攻的衔接帧（如金流监督三层）。`party_attack_speed(ctx, actor)` 给任意队员的普攻加攻速（如莱欧斯利四命在后台时的全队攻速、重云突破一领域内近战攻速）。两者在动作开始时读取（同 gcsim `Stat(AtkSpd)`）；gcsim 只在普通攻击状态中有值的来源（金流监督、狼的武功歌、图莱杜拉的回忆、松籁响起之时、塔利雅、罗莎莉亚一命、赛诺一命、荒泷一斗爆发）用 `battle.watchers.normal_attack_ongoing(ctx)` 判断：上一个前台动作是该角色的普攻且本帧不晚于其动画结束帧（gcsim 动画在 `TimePassed > AnimationLength` 时才结束），即首段普攻不加速。重击也按攻速缩放的角色（流浪者、荒泷一斗，同 gcsim）在 `adjust_timing` 中读取 `ctx.attack_speed()`（运行配置加全部适配器来源，上限 60%）。
- `party_cooldown_reduction(ctx, actor, cooldown_key)`：返回该适配器给队员 `actor` 的冷却键（如 `'skill'`、`'burst'`）提供的冷却缩减比例（0.15 表示缩短 15%），与迅捷之风元素共鸣（5%）加算叠加（同 gcsim `CDReduction`，如重云二命领域内 −15%）；在冷却起算帧（`cooldown_start_frame`）读取，同 gcsim `SetCDWithDelay`。
- `combo_keys`：持有者的这些动作不重置普攻段数，下一次 `normal` 接着上一段（如莱欧斯利的 `skill`、`dash`）。
- `keep_combo(state, key)`：按持有者状态决定这些动作是否保留普攻段数（与 `combo_keys` 相同的效果，`key` 为 `resolve_action` 之前的动作键；如兹白四命「月转时隙」中段数不会重置）。
- `uncounted_keys`：`resolve_action` 把普攻改成的这些动作既不推进也不重置普攻段数，段数保持该指令之前的状态（gcsim 同；如蓝砚腾跃时普攻抛出的翦月环 `ring`）。
- 直接月/星伤害（`Skill.reaction_damage`）命中后同样调用施法者适配器的 `resolved`（gcsim 的攻击回调，如兹白灵驹飞踏第二段的产球与浮光），但不调用 `roll_hit` 与全队的 `observe_hit`。
- `party_switch(ctx, previous, current)`：任意切人后对全队适配器调用（`before_switch` / `after_switch` 只通知退场与登场的角色本身），如尼可突破一观测登场角色。
- 视为由其他队员造成的追加攻击（如尼可的奥迹造影）：`FollowupAction.source_id` 写该队员，伤害按其面板结算并记在其名下；技能来源（`skill.source`）仍是声明它的角色，帧数据与附着按来源角色的帧表查找（如尼可 `timings.json` 的 `projection`），追加延迟先问 `source_id` 的适配器、再问其他队员的适配器。
- `on_particles(ctx, count, element)`：队伍拾取元素微粒或晶球后对全队适配器调用（如雷电将军突破一）。`ctx.reduce_cooldown(key, frames, member=...)` 可缩短其他队员的冷却（如雷电将军六命）。
- `charges(ctx, key)`：返回冷却键（`'skill'` 覆盖点按与长按，`'burst'`）的可使用次数；多于一次时冷却依次恢复，参考申鹤一命（`skills/shenhe/battle.py`）。不提供时按一次处理。
- 动作键约定：只有**施放元素爆发**的动作以 `burst` 开头（如 `burst`、`burst_ruin`），领域跳伤等后续动作不要用该前缀（申鹤用 `field_tick`）；调度器和装备（如昔日宗室之仪）据此识别施放。同理战技施放为 `skill` / `skill_hold`；角色另有以其他键施放的战技（如薇斯纳的 `windborne`、法尔伽的 `four_winds`）时，在注册中写 `skill_casts=(...)`，装备通过 `equipment.common.cast_kind` 统一识别。`resolve_action` 把 `dash` 改成其他键（替代冲刺，如神里绫华的 `senho`）时同样写 `dash_casts=(...)`，装备通过 `equipment.common.is_sprint` 识别冲刺与替代冲刺。
- 装备读取「辉映·星烁」用 `request.radiance`（`{角色 ID: 星超导 / 星扩散}`）；按帧战斗由反应系统同步，显式接口由调用方传入。
- 动作的冷却键默认为：`burst*` → `'burst'`，`skill`/`skill_hold` → `'skill'`，其余为动作键本身。不受普通爆发冷却限制的爆发变体（如菲林斯的雷霆交响 `burst_symphony`）在 `BattleAdapter.cooldown_keys` 中映射到自己的键；冷却不受其他效果影响时，在 `sample_cast` 用 `ctx.cooldown(key, frame)` 直接记录就绪帧（如北国枪阵）。冷却在效果结束时才开始（如雅珂达的战技在秘藏瓶清空时）用 `ctx.start_cooldown(key, frames)`，与动作自带冷却一样计入冷却缩减。
- 动作参数（gcsim 写法 `charged_attack[frames=24]`）：在 `BattleAdapter.action_params` 声明 `{动作键: frozenset(参数名)}`，调度器解析后放入 `SkillAction.params`；`adjust_timing` 中用 `ctx.action_params` 读取，`build_effects` 中读 `request.action.params`，取值的校验放在机制里（参考桑多涅 `plan_charged_attack`）。显式接口的 `cast_*` 函数用关键字参数传入。`scripts/compare_gcsim.py` 会把参数原样写入 gcsim 动作。
- 引导类动作持续到条件满足（如雅珂达的掠影追袭持续到秘藏瓶清空）：在 `BattleAdapter.hold_action(ctx, execution, next_category)` 返回动作可以结束的帧，或 None 立即结束；调度器每次等待后重新询问。
- 岩元素创造物用 `ctx.spawn_construct(key, frames, destroy=…)` 登记，由 [battle/constructs.py](src/gi_simulator/battle/constructs.py) 统一执行 3 个的上限，不要在角色里自己计数；需要响应「生成岩元素创造物」的角色实现 `on_construct`。
- 以 `burst` 开头的动作键一律视为施放元素爆发（`cast_kind`，宗室、焚曜千阳等据此触发）；爆发的持续伤害、追加动作不要以 `burst` 开头（如甘雨的冰棱为 `shard_tick`）。
- 冷却查询与重置用 `ctx.on_cooldown(key)` / `ctx.reset_cooldown(key)`（会清除多次充能中正在恢复的次数），参考祭礼剑与万叶一命；不要直接改 `ctx.cooldown()`。
- 「场上角色开始普通攻击时协同攻击」类机制（夜兰、行秋的爆发）在 `prepare_inputs` 中用 `battle/watchers.py::normal_attack_started()` 判断，再自行加 `ctx.gate()` 限频，并用 `ctx.schedule(ctx.frame, ...)` 延后启动动作，不要在该回调里直接 `start_action`。

命中晚于 gcsim 快照的攻击（gcsim `QueueAttack` 的快照延迟早于命中延迟，或 `QueueAttackWithSnap` 复用较早的快照；如射击时锁定面板、飞行后命中的投射物）在帧表写 `snapshot_frame`（全部段）或 `hit_snapshot_frames`（逐段），引擎在该帧冻结面板（参考迪卢克爆发、娜维娅普攻第三段）。gcsim 弓箭 / 法器弹体的快照为出手帧（`hitmark`），命中为 `hitmark + travel`，帧表写出手帧，`travel` 参数只推迟命中；适配器若因前摇等原因整体平移命中帧，用 `battle.timing.shift_snapshot(timing, frames)` 一并平移锁面板帧（参考恰斯卡普攻、甘雨六命）。追加攻击（`followup`）的 `snapshot_frame` 自触发时刻起算（参考纳西妲灭净三业、白术灵气脉）。锁面板时还要改动快照（如可莉重击消耗爆裂火花加入增伤）、复制其他动作的面板或供后台攻击沿用时，才在适配器中调用 `ctx.freeze_stats(execution)`；沿用本动作已锁定的面板用 `execution.frozen()`（参考基尼奇六命）。

使用 [BattleContext](src/gi_simulator/battle/context.py) 的 `ready/gate`、`schedule`、`version/current`、状态和周期接口。门控已按所有者与扩展隔离；不要另建全局计时器，也不要在适配器重新计算同一伤害或重复执行战斗 Hook。

### 帧数据

在角色包的 `timings.json`（如 `skills/eula/timings.json`）为用户动作和后台动作补充必要配置。文件结构：

```json
{
  "character": "kamisatoayaka",
  "actions": {"normal_attack_1": {"duration_frames": 22, "hit_frames": [8]}},
  "periods": {"ayaka.frostflake_cut": [104, 15]},
  "coordinated_delays": {"xingqiu": 7},
  "coordinated_variants": {"<形态名>": {"xingqiu": 12}}
}
```

- `character` 是角色键（可能与目录名不同，如 `ayaka` 目录的 `kamisatoayaka`）；`actions` 和协同延迟的键不带角色前缀，加载时补成 `角色键.动作键`。
- `periods` 的键是完整的周期效果 ID（`PeriodicEffect.effect_id`），不补前缀；同一 ID 只能出现在一个文件里。
- 没有内容的段可以省略。`battle/timing.py` 首次使用时读取 `data/battle_timings.json` 的全局参数和全部 `skills/*/timings.json`，校验后合并；文件随包发布（`pyproject.toml` 的 package-data）。

可选的两段：`"include": "<文件名>"` 引入 `data/` 下多个角色共用的帧表（同名动作以角色自己的为准）；`"variants": {"<版本>": {"actions": {…}, "coordinated_delays": {…}}}` 写某个版本与默认版本不同的动作（整条替换，不逐字段合并）。版本在注册时用 `variants=(默认, …)` 声明，队员用 `PartyMember.variant` 选择，冲刺与跳跃也按该版本的体型取帧。

各项要求：

1. 必需的 `duration_frames`、`hit_frames`；无伤害动作使用空命中列表，不用缺省值掩盖缺失数据。
2. 按机制设置施放效果、治疗、能量消耗、冷却、产球、动作衔接和可保留命中的时机。
3. 核对周期次数、首次延迟、间隔、持续时间及中断行为；不要把未知 `interval=None` 当成零间隔。
4. 为元素命中核对 `aura_units`、`icd_group`、`icd_frames`、`icd_hits` 或 `icd_sequence`、`hit_applications`、钝击和是否命中草原核。不同段需要不同附着时使用逐段配置。
5. 下落攻击的「下坠期间伤害」不是独立动作：用户写 `low_plunge[collision=1]` / `high_plunge[collision=1]`，由引擎统一处理（[skills/plunge.py](src/gi_simulator/skills/plunge.py)），角色不要声明或解析 `collision` 参数。角色只需：伤害分量 `plunge_collision`（形态下落为 `<前缀>plunge_collision`，如 `pactsworn_plunge_collision`）及机制里对应键的伤害；`timings.json` 里同名键的 `hit_frames[0]` 写碰撞相对下落开始的命中帧（gcsim 的 `collisionHitmark`，没有时取低空下落命中帧 − 6 并在代码里注释），`duration_frames` 写 0；随状态变化的碰撞帧在 `adjust_timing` 里按 `plunge_collision` 键调整（如魈在闲云仙力助推下）。碰撞默认不附着元素（gcsim 碰撞元素量均为 0）。构造碰撞伤害时引擎会先按碰撞键调用一次 `build_effects`、只取伤害，所以碰撞键的分支不要改状态；某个状态下没有碰撞时在该分支里报错。
6. 未充分确认的帧数据设置 `provisional=true`，在示例/说明中写明精度边界。不要凭空声称与游戏逐帧一致。
7. 按 gcsim 的快照延迟设置 `snapshot_frame` / `hit_snapshot_frames`（见上文）；锁面板的持续效果若不在动作生效帧冻结（例如香菱旋火轮在第 56 帧），设置 `periodic_snapshot_frame`；普攻协同攻击（行秋、夜兰）的起手延迟写在本角色的 `coordinated_delays`（触发者键 → 帧数，取自 gcsim 的 AnimationStartDelay），新角色要补上自己的值；随形态变化的延迟（如达达利亚近战状态）写在 `coordinated_variants` 的形态名下，并由适配器的 `coordinated_variant(state)` 返回形态名。

实际覆盖顺序是内置数据 → profile → combo 模板 → 单次命令；按字段合并，`None` 继承。动作的锁面板用 `snapshot_frame`；锁面板的持续伤害改为在 `PeriodicEffect` 上设置 `snapshot=True`，并把不应锁定的增益机制 ID 放进 `dynamic_mechanisms`（参考申鹤 `open_burst_field`）；引擎负责冻结与读取（`engine/snapshots.py`），角色代码不要自行缓存面板。机制声明可加 `'snapshot': 'live'`，表示该增益总在命中时读取、任何锁面板都不冻结（对应 gcsim 在伤害时结算的攻击修正，例如申鹤突破四、芙宁娜普世欢腾、祭星者之望照夜之镜、黄金剧团后台加成）；持有者自身装备的此类增益按命中时的装备状态与前后台收集。锁面板命中的超激化 / 蔓激化加算总按实时元素精通。适配器用 `ctx.start_action(action, snapshot=ctx.get_period(key)['snapshot'])` 让追加攻击沿用某个持续效果的锁面板（如菲谢尔突破四、六命使用奥兹的面板）。

### 生命之契与角色自身附着

- 生命之契记在 `HealthState.bond`（绝对数值，至多生命值上限的 200%）。赋予或消耗用 `HealthChange(reason='bond', amount=±数值)` 交给 `settle_health()`；受到治疗时先抵消生命之契（按完整治疗量减少），剩余部分才恢复生命值（gcsim 同）。装备通过 `EquipmentEffects.health_changes` 描述生命值或生命之契变化（如赤月之形），未初始化生命值时跳过。只接受特定治疗的角色在 `modify_healing` 中把其他治疗量改为 0（参考 `skills/arlecchino/`）。
- 当前场上角色身上的元素（如鼓舞领域每次判定附着的火元素）用 `ctx.apply_self_aura(element, frames)` 记录；它不参与敌人身上的反应，只供判定范围覆盖角色的元素转化读取（`ctx.absorbable_elements_around_player`，如万叶）。判定范围在敌人处的转化（如砂糖的大型风灵）仍用 `ctx.absorbable_elements`。`apply_self_aura` 的 `units` 默认 1U，重复附着保持衰减速度、取较大量；每次附着（含补充已有附着）都发出 `SelfAuraEvent(source_id=施加者, target_id=场上角色, element)`，「承受元素附着后」的装备在 `on_event` 里读取（参考 `equipment/weapons/talking_stick/`）。风元素影响角色自身时用 `ctx.self_swirl(units)`（如蒲公英领域每次判定）：逐元素消耗自身附着，5 帧后由该角色对敌人造成扩散伤害并附着，返回被扩散的元素列表（参考 `skills/jean/battle.py`）。

### 反应与特殊资源

复用 [REACTIONS.md](REACTIONS.md) 的能力、反应修正与资源接口。元素属性不能自动代表开启月/星反应；需要 `reaction_capabilities` 等明确声明。独立反应伤害有专用观察流程，不应再当普通命中重复通知或入账。

### 简化 JSON 手法

支持 `ActionCommand` 不一定就支持 `configs/battle/sequence.json` 风格的简化手法。[battle/config.py](src/gi_simulator/battle/config.py) 的 `_talent_category()` 只识别通用动作名：`normal`、`normal_attack_N`、`charged_attack`、`low_plunge`、`high_plunge`（可带 `collision=1`）、`dash`、`jump`、`walk_<帧数>`（普攻天赋），`skill`、`skill_hold`（战技），`burst`（爆发）。

角色专属的用户动作名（形态动作、强化动作等）在 `BattleAdapter.talent_categories` 中声明，值为 `'normal'`、`'skill'` 或 `'burst'`，例如丝柯克的 `flash_normal_attack_1`、`burst_extinction`（见 `skills/skirk/battle.py::TALENT_CATEGORIES`）。不要修改配置编译器的通用集合，也不要把伤害公式写进编译器。确需用户直接填写新动作名时，补对应的配置测试；内部周期/追击动作不必全部暴露为用户指令。

## 9. 机制说明与运行日志

每个内置实现提供 `MECHANISMS`，每条包含 `id`、`name`、`phase`、`condition`、`effect`、`implementation`。`source` 由注册来源补充，`implementation` 使用能解析为可调用对象的 `module:function`。

机制表是索引和说明，不执行条件表达式。必须同时实现真实规则；常驻效果、失败条件、消耗、刷新、到期和命座分支都应有相应说明。套装常驻项使用 `static_2pc` / `static_4pc` 可与通用收集日志保持一致。

装备日志复用 [equipment/explanation.py](src/gi_simulator/equipment/explanation.py) 的 `explain()`、`collected()`、`effect_origin()`；角色参考已有 `record_rule()` 和 Buff 来源登记方式。持久 `AppliedEffect` 保存 `origin`，保证关闭追踪时创建的效果，在后续动作仍能识别来源。

日志中的 `mechanism_id` 应与声明一致。记录未触发原因及关键状态变化；重复查询 Buff 只表示收集，不能伪装成再次获得效果。开启/关闭日志、格式化结果不能改变伤害、次数或 RNG 状态。

完成后执行：

```powershell
python scripts/generate_mechanism_docs.py
python scripts/generate_mechanism_docs.py --check
```

生成器管理 `docs/characters/`、`docs/weapons/`、`docs/artifacts/` 内的 Markdown，并清理这些目录中的过期文件。不要直接编辑生成结果或在这些目录存放手写指南；修改 `definition.py` 后重新生成。根目录的本文、`BATTLE.md` 与 `REACTIONS.md` 是手写文档。

## 10. 测试与完成标准

### 按机制选择验收用例

| 范围 | 至少覆盖的关键行为 |
| --- | --- |
| 身份与数据 | 键/ID 一致，参数语义正确，技能等级边界，武器等级/突破/精炼，描述变化或缺字段时明确失败 |
| 角色 | 单段与多段、伤害类型、基础/最终天赋等级、涉及的命座及突破门槛、前后台、合法与非法动作 |
| 武器 | R1～R5 被动参数、常驻与条件效果、武器类型匹配、多人同武器状态隔离、非触发事件 |
| 圣遗物 | 未达门槛/2件/4件、二件与四件组合、静态属性不重复、动态触发、队伍效果刷新/互斥 |
| 时序 | 本段前/后、未命中、零伤害命中、多段资格消耗、冷却边界、独立层到期、刷新使旧到期任务失效、切人 |
| 状态 | 输入请求不被修改，结果副本独立，动作结果可连续传递，临时输入被清除，状态/输入/报告 JSON 往返 |
| 战斗 | 默认与覆盖帧、周期与追击、附着 ICD、能量/产球、同种子确定性、每场适配器状态独立 |
| 可解释性 | 机制 ID 可解析、触发与未触发记录、Buff 来源、开启/关闭日志数值一致、生成文档同步 |

用独立算式和明确状态断言验证结果，避免用同一待测函数计算“期望值”。新机制测试使用可复现的固定数据，不在测试中临时抓取最新上游。新增注册可能使现有测试枚举更多武器/套装，需同步相关 fixture；尤其套装别名解析会读取已注册套装记录，不能只补目标测试而忽略共享 fixture。

### 装备的 gcsim 对照

单元测试与实现出自同一份理解，能查出写错和漏写，查不出“理解错但自洽”的口径问题：按命中还是施放触发、多段攻击叠几层、零伤害命中与后台/召唤物攻击是否计入、增益生效帧、锁面板时冻结还是实时读取、内置冷却、层数独立到期还是统一刷新、切人后是否保留。gcsim 是独立实现，用它补这一层。

- 纯常驻属性或无时序的简单条件增伤（如「战技与爆发伤害提高 X%」）、纯 `automatic` 套装：只做单元测试。
- 涉及叠层、触发、冷却、到期、锁面板或队伍效果的武器 / 套装：
  1. 实现前读 gcsim 的实现（`../gcsim/internal/weapons/<类型>/<key>/`、`../gcsim/internal/artifacts/<key>/`），对齐触发口径与时序；与本地描述冲突时按本地数据实现，并在常量旁注释差异。
  2. 实现后把它换进 `examples/gcsim/` 中持有者武器类型匹配、手法能覆盖其触发条件的已有队伍（优先只替换一个角色的装备，不改手法），运行 `python scripts/compare_gcsim.py <队伍> --detail`；没有合适队伍时可新建一支最小队伍。差异需用 `scripts/gcsim_hits.py ... --buffs` 逐段定位到原因：属于本项目的问题就修复；属于 gcsim 与本地描述不同或已知的同帧结算差异，就记入 [GCSIM.md](GCSIM.md)。
  3. 在 GCSIM.md 结果表补一行（或更新被替换装备那支队伍的行），写明装备与差异；若因此改了已有队伍的配置，同步更新该行原有的数字。
  4. gcsim 未实现该装备时跳过对照，在 GCSIM.md 的已知差异中注明“gcsim 未实现”。

动态注册测试参考 `tests/test_registration_extensions.py`：用 `monkeypatch` 复制并隔离注册表，防止污染其他测试。保留“导入和注册不读资源”的保证。部分既有集成测试依赖本地资源，缺数据时先按 README 准备，不把环境失败当机制通过。

### 常用参考与命令

| 扩展需求 | 优先参考 |
| --- | --- |
| 普通多段、治疗、命座 | `skills/escoffier/`、`tests/test_actions.py`、`tests/test_constellations.py` |
| 形态、特殊资源、多段资格 | `skills/skirk/`、`tests/test_skirk.py` |
| 血量联动、后台持续效果 | `skills/furina/`、`tests/test_furina.py` |
| 反应能力、特殊事件 | `skills/vodyanitsa/`、`tests/test_reaction_engine.py` |
| 常驻加成与治疗后被动 | `equipment/weapons/symphonist_of_scents/`、`tests/test_weapons.py` |
| 生命变化叠层和到期 | `equipment/weapons/splendor/`、`tests/test_equipment_runtime.py` |
| 暴击门控 / 切人效果 | `equipment/weapons/favonius/`、`equipment/weapons/thrilling_tales/` |
| 静态套装与动态窗口 | `equipment/artifacts/golden_troupe/`、`tests/test_artifacts.py` |
| 战技命中 / 反应触发套装 | `equipment/artifacts/tenacity/`、`equipment/artifacts/scroll/`、`tests/test_support_equipment.py` |
| 通用扩展契约 | `tests/test_registration_extensions.py`、`tests/test_parameter_exports.py`、`tests/test_battle_adapters.py` |
| 核心边界、事件注册、能量资源、动作分类 | `tests/test_core_boundaries.py` |

所有命令从项目根目录执行。先运行新增机制及相关测试，再运行公共契约检查，例如：

```powershell
python -m pytest -q tests/test_core_boundaries.py tests/test_registration_extensions.py tests/test_character_catalog.py tests/test_parameter_exports.py tests/test_mechanism_catalog.py
python -m pytest -q tests/test_shared_runtime.py tests/test_event_integration.py tests/test_battle_adapters.py tests/test_battle_config.py
python scripts/generate_mechanism_docs.py --check
```

新增内置注册后，交付前运行完整回归 `python -m pytest -q`，因为目录枚举、资源校验与配装解析可能影响其他内容。运行新建的 `examples/<key>.py`（使用 `python -m examples.<key>`）以及涉及的战斗配置，确认实际入口可用。不要仅以 `import` 成功或总伤害大于零作为验收。

### 交付检查清单

- [ ] 已确认上游身份、参数和数据版本；未知数据或简化假设已说明。
- [ ] 按职责拆分模块，完成内置注册；导入不读资源，无新增全局战斗状态。
- [ ] 骨架生成的 TODO 全部完成：包内不再有 `NotImplementedError`，`ARTIFACT_RULES_READY` 等占位开关已移除或置为完成，草拟的伤害分量已逐项核对。
- [ ] 单段、动作、装备联动及本次承诺的命座/天赋实现完整，百分比和等级只转换一次。
- [ ] 持久状态、临时输入、效果来源及事件时机正确，未重复结算常驻属性或反应伤害。
- [ ] 若承诺战斗支持，已补帧数据、适配器、到期/冷却/附着，以及必要的简化动作分类。
- [ ] 新增冷却、产球间隔、触发间隔时，查 gcsim 对应写法选 `inclusive`；常量写标称帧数，不要手动 +1。
- [ ] 已补固定数据与有判别力的测试，相关检查和完整回归通过；无法运行的检查说明原因。
- [ ] 新角色、以及有叠层/触发/冷却/锁面板机制的武器和套装，已完成 gcsim 对照并记入 GCSIM.md（gcsim 未实现时注明）。
- [ ] 已提供可运行示例、更新 README 的支持范围及必要公开导出。
- [ ] 已更新 `MECHANISMS` 并重新生成文档，`--check` 通过。
- [ ] 交付说明列出新增能力、验证结果、尚未支持部分和精度边界。

## 11. 可复用的 agent 任务描述

```text
请先阅读根目录 EXTENDING.md、README.md，以及目标最接近的已有实现。
先运行 python scripts/new_extension.py <类型> <上游键> [--stateful] [--battle] --register 生成骨架，
逐项核对草拟内容，再实现所有 TODO（不得留下 NotImplementedError）。
本次新增：<角色 / 武器 / 圣遗物名称与上游键>。
范围：<命座 / 精炼 / 单段 / 动作 / 按帧战斗 / 简化 JSON 支持要求>。
未知项：<查不到、使用默认值的机制或帧数据>。

沿用 extensions 注册、现有状态和事件接口，实现独立模块；通过
BattleAdapter 接入时间行为。补充验证、固定 fixture、相关测试和可运行示例，
更新机制声明及生成文档。完成后说明测试结果、未支持内容和假设。
```
