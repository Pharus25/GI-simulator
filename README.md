# GI Simulator

开发扩展请先阅读根目录的 [角色、武器与圣遗物扩展指南](EXTENDING.md)，其中包含模块职责、注册方式、事件与时间适配、数据校验及验收清单，供维护者和后续 agent 使用。

按帧战斗支持七元素附着、普通反应、三种月反应与星超导/星扩散，包含共存附着、持续伤害、草原核、反应资源及多人贡献结算。配置说明见 [BATTLE.md](BATTLE.md)，规则、公式与角色接入接口见 [元素反应文档](REACTIONS.md)。单次伤害/动作计算仍使用显式反应输入，不自动维护敌人附着。运行 `python -m examples.reactions` 可执行普通、草、月、星四组示例。

按帧战斗支持独立队伍配装和简洁动作顺序配置。在 IDE 中直接运行 `scripts/run_battle.py`，自动读取 `configs/battle/run.json`；手法写在 `configs/battle/sequence.json`，配装与天赋写在 `configs/battle/team.json`。模拟器自动切人并读取内置动作帧，输出位置、随机种子和日志开关在运行配置中设置。使用方法和精度边界见 [BATTLE.md](BATTLE.md)。

机制文档按 [角色](docs/characters/)、[武器](docs/weapons/)、[圣遗物](docs/artifacts/) 分类，每个条目单独生成。运行 `python scripts/generate_mechanism_docs.py` 更新文档，运行 `python scripts/generate_mechanism_docs.py --check` 检查是否同步；`docs/` 仅存放生成文件，重新生成时会清理过期 Markdown。角色、武器、圣遗物统一拆为 `definition / buffs / mechanics / hooks / models / validation`；`collect_buffs()` 负责收集当前生效的增益，公开计算入口负责结算。

源码按职责放在 `src/gi_simulator/`：`catalog/` 管理角色身份与名称解析，`extensions/` 管理机制注册，`engine/` 负责计算与状态访问，`data/` 负责数据加载和资源路径。模型、角色机制、装备与外部服务分别位于 `models/`、`skills/`、`equipment/`、`integrations/`。公开接口继续通过 `from gi_simulator import ...` 导入。

独立工具位于 `scripts/`。原根目录 `gi.py` 已移至 `scripts/showcase.py`，可用 `python -m scripts.showcase` 运行；该展柜展示工具沿用原有的 Rich 和 Enka Redis 缓存依赖及 UID 配置。

原神伤害、治疗与显式队伍动作计算工具。支持未暴击/暴击/期望伤害、配装、命座效果、生命值变化和逐段 Buff 日志。

本页以**爱可菲**为例说明项目功能。角色机制见 [爱可菲](docs/characters/escoffier.md)、[丝柯克](docs/characters/skirk.md)、[芙宁娜](docs/characters/furina.md)、[沃雅妮莎](docs/characters/vodyanitsa.md)、[申鹤](docs/characters/shenhe.md)、[茜特菈莉](docs/characters/citlali.md)、[夜兰](docs/characters/yelan.md)、[行秋](docs/characters/xingqiu.md)、[枫原万叶](docs/characters/kaedeharakazuha.md)、[奥黛塔](docs/characters/odette.md)、[桑多涅](docs/characters/sandrone.md)、[薇斯纳](docs/characters/vesna.md)、[法尔伽](docs/characters/varka.md)、[砂糖](docs/characters/sucrose.md)、[神里绫华](docs/characters/kamisatoayaka.md)、[珊瑚宫心海](docs/characters/sangonomiyakokomi.md)、[香菱](docs/characters/xiangling.md)、[班尼特](docs/characters/bennett.md)、[伊涅芙](docs/characters/ineffa.md)、[菲林斯](docs/characters/flins.md)、[爱诺](docs/characters/aino.md)、[菈乌玛](docs/characters/lauma.md)、[哥伦比娅](docs/characters/columbina.md)、[雷电将军](docs/characters/raidenshogun.md)、[纳西妲](docs/characters/nahida.md)、[妮露](docs/characters/nilou.md)、[白术](docs/characters/baizhu.md)、[久岐忍](docs/characters/kukishinobu.md)、[玛拉妮](docs/characters/mualani.md)、[夏沃蕾](docs/characters/chevreuse.md)、[菲谢尔](docs/characters/fischl.md)、[艾尔海森](docs/characters/alhaitham.md)、[阿蕾奇诺](docs/characters/arlecchino.md)、[达达利亚](docs/characters/tartaglia.md)、[莱欧斯利](docs/characters/wriothesley.md)、[克洛琳德](docs/characters/clorinde.md)、[八重神子](docs/characters/yaemiko.md)、[恰斯卡](docs/characters/chasca.md)、[欧洛伦](docs/characters/ororon.md)、[娜维娅](docs/characters/navia.md)、[基尼奇](docs/characters/kinich.md)、[艾梅莉埃](docs/characters/emilie.md)、[尼可](docs/characters/nicole.md)、[塔利雅](docs/characters/dahlia.md)、[蓝砚](docs/characters/lanyan.md)、[兹白](docs/characters/zibai.md)、[莉奈娅](docs/characters/linnea.md)、[卡齐娜](docs/characters/kachina.md)、[瓦列里](docs/characters/valeriy.md)、[米提亚](docs/characters/mitya.md)、[洛恩](docs/characters/lohen.md)、[奈芙尔](docs/characters/nefer.md)、[叶洛亚](docs/characters/illuga.md)、[雅珂达](docs/characters/jahoda.md)、[阿罗夏](docs/characters/alyosha.md)、[布伦妮](docs/characters/prune.md)、[琴](docs/characters/jean.md)、[迪卢克](docs/characters/diluc.md)、[刻晴](docs/characters/keqing.md)、[可莉](docs/characters/klee.md)、[莫娜](docs/characters/mona.md)、[七七](docs/characters/qiqi.md)、[温迪](docs/characters/venti.md)、[阿贝多](docs/characters/albedo.md)、[魈](docs/characters/xiao.md)、[优菈](docs/characters/eula.md)、[宵宫](docs/characters/yoimiya.md)、[埃洛伊](docs/characters/aloy.md)、[荒泷一斗](docs/characters/aratakiitto.md)、[神里绫人](docs/characters/kamisatoayato.md)、[梦见月瑞希](docs/characters/yumemizukimizuki.md)、[提纳里](docs/characters/tighnari.md)、[赛诺](docs/characters/cyno.md)、[流浪者](docs/characters/wanderer.md)、[迪希雅](docs/characters/dehya.md)、[林尼](docs/characters/lyney.md)、[闲云](docs/characters/xianyun.md)、[千织](docs/characters/chiori.md)、[瓦雷莎](docs/characters/varesa.md)、[希格雯](docs/characters/sigewinne.md)、[杜林](docs/characters/durin.md)、[芭芭拉](docs/characters/barbara.md)、[安柏](docs/characters/amber.md)、[凯亚](docs/characters/kaeya.md)、[丽莎](docs/characters/lisa.md)、[诺艾尔](docs/characters/noelle.md)、[雷泽](docs/characters/razor.md)、[米卡](docs/characters/mika.md)、[罗莎莉亚](docs/characters/rosaria.md)、[迪奥娜](docs/characters/diona.md)、[北斗](docs/characters/beidou.md)、[重云](docs/characters/chongyun.md)、[云堇](docs/characters/yunjin.md)、[辛焱](docs/characters/xinyan.md)、[嘉明](docs/characters/gaming.md)、[烟绯](docs/characters/yanfei.md)、[凝光](docs/characters/ningguang.md)、[瑶瑶](docs/characters/yaoyao.md)、[托马](docs/characters/thoma.md)、[九条裟罗](docs/characters/kujousara.md)、[早柚](docs/characters/sayu.md)、[五郎](docs/characters/gorou.md)、[绮良良](docs/characters/kirara.md)、[鹿野院平藏](docs/characters/shikanoinheizou.md)、[伊法](docs/characters/ifa.md)、[伊安珊](docs/characters/iansan.md)、[菲米尼](docs/characters/freminet.md)、[琳妮特](docs/characters/lynette.md)、[夏洛蒂](docs/characters/charlotte.md)、[柯莱](docs/characters/collei.md)、[多莉](docs/characters/dori.md)、[坎蒂丝](docs/characters/candace.md)、[卡维](docs/characters/kaveh.md)、[赛索斯](docs/characters/sethos.md)、[莱依拉](docs/characters/layla.md)、[珐露珊](docs/characters/faruzan.md)。加载其他角色基础属性不代表已经实现其技能机制。

## 1. 安装与准备数据

使用 Python 3.12 或更高版本，在项目根目录执行：

```bash
python -m pip install -e .
python scripts/update_game_data.py --skip-enka --genshindb-ref 49a6544a6c6ae36089cb42fa591fc46f01de8bcf
python -m examples.escoffier
```

固定版本便于复现。首次使用必须下载数据；之后计算使用本地资源。需要 Enka 展柜导入时，运行完整更新命令下载 Enka 资源：

```bash
python scripts/update_game_data.py --genshindb-ref 49a6544a6c6ae36089cb42fa591fc46f01de8bcf
```

省略 `--genshindb-ref` 更新到上游最新版本；数值或必要字段校验失败时需先核对数据与机制变化。更新前关闭运行中的模拟。genshin-db 默认保存在 `assets/genshindb/`，Enka 资源在 `.enka_py/assets/`。

每次更新都会从上游目录发现并下载**全部角色、武器和圣遗物**，包括未注册战斗机制的条目。同步范围为简体中文的角色资料、天赋、命座、武器、圣遗物，以及对应的 `stats` 数值表、`curve` 成长曲线、`index` 索引、`image` 图片映射、`url` 链接和 `version` 版本 JSON。上游新增条目会在下次更新时自动下载，无需先注册到模拟器；数据齐全后，技能和装备的战斗机制仍需在项目中实现。

以后只更新这批 genshin-db 数据，运行：

```bash
python scripts/update_game_data.py --skip-enka
```

所有文件使用同一版本下载。下载失败、目录列表不完整、JSON 损坏或机制校验失败时保留原有数据。

使用自定义资源目录时，在更新和计算前都设置：

```powershell
$env:GI_SIMULATOR_ASSETS = 'D:\GI-assets'
python scripts/update_game_data.py --skip-enka
```

数据会写入该目录下的 `genshindb/`。

游戏数据文件在一个进程内只解析一次，技能参数、武器、套装和命座查询都共享同一份结果；切换 `GI_SIMULATOR_ASSETS` 会读取对应目录的数据。查询返回的字典和列表是只读的，修改会抛出 `TypeError`，需要改动时先用 `copy.deepcopy()` 复制（得到普通的 `dict` / `list`）。进程运行期间手工修改了资源文件，调用 `from gi_simulator import clear_data_cache; clear_data_cache()` 后才会重新读取；更新脚本成功完成后会自动清空缓存。

## 2. 选择角色、武器和圣遗物

后续示例按顺序运行，共用本节的 `character`、`weapon` 和 `artifacts`。

```python
from gi_simulator import load_character, load_weapon, artifacts_from_stats
from gi_simulator.skills.escoffier import actions as escoffier

character = load_character("escoffier", level=90, ascension=6)
weapon = load_weapon("香韵奏者", level=90, ascension=6, refinement=1)
main_stats = dict(sands="attack_percent", goblet="cryo_damage_bonus", circlet="crit_damage")
artifacts = artifacts_from_stats(
    main_stats=main_stats,
    substats={"attack_percent": 49.55, "crit_rate": 33.05, "crit_damage": 66.05},
    sets={"goldentroupe": 4},
)
```

角色可用中文名、英文键或 ID 加载，默认 90 级、突破 6。角色英文键忽略大小写和首尾空格，例如 `" Furina "`。武器可用中文名、英文键或 ID，默认 90 级、突破 6、精炼 1；一、二星武器没有副属性和被动，默认 70 级、突破 4，不能突破到 5 阶以上或精炼；武器类型须与角色匹配。

血量、角色/装备状态、触发输入及外部事件的角色参数也接受英文键，例如 `"furina"`、`"skirk"`、`"kaeya"`；也支持数字 ID 和 JSON 中的数字字符串。入口统一转换为整数 ID，结果和序列化中的角色标识保持 ID。同一容器同时传角色名和对应 ID 会报重复来源错误。`resolve_character_id("kaeya")` 可显式取得 ID；已注册角色无需读取资源，其他英文键按需读取本地角色元数据。

目前武器支持香韵奏者、苍耀、静水流涌之辉、西风剑、讨龙英杰谭、息灾、祭星者之望、若水、祭礼剑、苍古自由之誓；套装支持黄金剧团、深廊终曲、千岩牢固、烬城勇者绘卷、冰风迷途的勇士、昔日宗室之仪、翠绿之影、绝缘之旗印、沉沦之心，`sets={}` 表示散件。

`artifacts_from_stats()` 按五件五星满级构建：花和羽固定提供生命与攻击，沙杯冠显式指定。`substats` 只填副词条汇总，不含主词条、基础面板或套装效果。固定属性输入数值，百分比输入百分数：`crit_rate=33.05` 表示增加 33.05 个百分点。

配装支持以下两种填写方式（另有 Enka 导入），均返回同一种 `ArtifactBuild`，可用于伤害、治疗和战斗模拟：

| 输入方式 | Python 入口 | 队伍 JSON 的 `mode` |
| --- | --- | --- |
| 选择主词条并输入副词条合计 | `artifacts_from_stats()` | `manual` |
| 手动输入圣遗物主副词条合计 | `artifacts_from_totals()` | `totals` |

当前示例使用 `manual` 格式。队伍 JSON 的具体写法见 [BATTLE.md](BATTLE.md#圣遗物输入方式)。

Python 也可直接将同一份 JSON 配装字典交给统一入口 `build_artifacts()`：

```python
from gi_simulator import build_artifacts

artifacts = build_artifacts({
    "mode": "manual",
    "main_stats": main_stats,
    "substats": {"attack_percent": 49.55, "crit_rate": 33.05, "crit_damage": 66.05},
    "sets": {"黄金剧团": 4},
})
```

`artifacts_from_stats()` 和 `artifacts_from_totals()` 是这套入口的便捷封装；`ArtifactBuild` 直接加载 JSON 时也使用同一套输入转换与校验。Enka 导入保留单件校验及副词条汇总，套装名称和 ID 统一转换为英文键。配装在构造时校验一次，之后计算直接使用；构造后再原地修改嵌套的字典或列表不会被重新检查，需要时用 `build_artifacts(existing_build)` 重新校验并得到独立副本。

常用词条键为 `flat_hp`、`flat_attack`、`flat_defense`、`hp_percent`、`attack_percent`、`defense_percent`、`crit_rate`、`crit_damage`、`elemental_mastery`、`energy_recharge`。主词条还支持相应伤害杯及 `healing_bonus` 冠。

### 手动输入总圣遗物属性

```python
from gi_simulator import artifacts_from_totals

total_build = artifacts_from_totals(
    total_stats={
        "flat_hp": 4780,
        "flat_attack": 311,
        "attack_percent": 96.15,
        "cryo_damage_bonus": 46.6,
        "crit_rate": 33.05,
        "crit_damage": 128.25,
    },
    sets={"黄金剧团": 4},
)
```

这里填写所有圣遗物的**主词条＋副词条合计**，包含花、羽的主词条；不会再自动补主词条。只填圣遗物自身贡献，不含角色基础值、突破、武器、套装效果或其他 Buff。例如圣遗物增加50%充能时填 `energy_recharge=50`，不填角色最终面板的150。套装效果仍通过 `sets` 自动结算，不能预先计入 `total_stats`；此模式最多指定五件套装归属，不校验合计值能否由实际单件组成。

各种模式均可通过 `.stat_totals` 查看主副词条合计，通过 `.to_display_dict()` 查看属性与套装说明；保存和恢复使用 `model_dump_json()` 与 `ArtifactBuild.model_validate_json()`。

### 从圣遗物面板贡献转换

如果已知的是“圣遗物使攻击增加1197”，其中已经包含攻击百分比按角色与武器基础攻击的换算，应使用独立入口 `artifacts_from_contributions()`。`contributions` 只填写圣遗物带来的面板增加值，包含主词条，不含角色基础值、突破、武器自身属性、套装效果或 Buff。

```python
from gi_simulator import artifacts_from_contributions, load_character, load_weapon

contribution_character = load_character("escoffier", level=100, ascension=6)
contribution_weapon = load_weapon("symphonistofscents", refinement=5)
contribution_build = artifacts_from_contributions(
    character=contribution_character,
    weapon=contribution_weapon,
    main_stats=dict(sands="attack_percent", goblet="cryo_damage_bonus", circlet="crit_damage"),
    contributions={
        "hp": 4780, "attack": 1197, "defense": 16,
        "crit_rate": 58.3, "crit_damage": 135.2,
        "energy_recharge": 27.9, "cryo_damage_bonus": 46.6,
    },
    sets={"黄金剧团": 4},
)
```

`hp`、`attack`、`defense` 是换算后的增加值；不能与 `flat_attack`、`attack_percent` 等原始词条键混用。其他百分比仍按百分点填写。入口保留所选五星满级主词条，将未知副词条组合表示为等效固定属性，再交给统一配装入口处理；输入不足以覆盖主词条或包含所选主词条无法提供的额外伤害加成时会报错。

这不能反推出真实副词条比例，所得配装只适用于转换时的角色基础属性和武器。更换角色、等级或武器后，应重新提供对应配装的面板贡献。返回值是普通 `manual` 配装，可保存为 JSON 后用于队伍配置；队伍 JSON 中不直接接受 `contributions`。爱可菲示例使用此入口。

### 从 Enka 导入圣遗物

以下函数需要联网和真实 UID，定义后由调用方传入 UID 执行：

```python
from gi_simulator import fetch_enka_characters, select_enka_character, artifacts_from_enka

async def import_artifacts(uid):
    characters = await fetch_enka_characters(uid)
    donor = select_enka_character(characters, "escoffier")
    return artifacts_from_enka(donor)
```

`await import_artifacts(uid)` 返回配装；普通脚本可用 `asyncio.run(import_artifacts(uid))`。需要公开展示角色详情。导入后搭配本地 `load_character()` 角色使用，不把展示柜的最终面板再次当作基础面板。

也可以直接将 Enka 完整角色传给独立伤害计算，但其面板已包含装备，不能再叠加 `weapon` 和 `artifacts`。

## 3. 计算单段伤害与添加 Buff

```python
from gi_simulator import Buff, Enemy, SimulationRequest, calculate_damage

result = calculate_damage(SimulationRequest(
    character=character,
    weapon=weapon,
    artifacts=artifacts,
    constellation=0,
    skill=escoffier.skill_tick(level=10),
    off_field=True,
    buffs=[Buff(name="额外攻击力", attack_percent=20)],
    enemy=Enemy(level=90, resistance=10),
))
print(result.non_critical, result.critical, result.expected)
print(result.to_display_json())
```

`off_field=True` 指明后台；`resistance=10` 表示所有元素 10% 抗性，按元素区分时写 `Enemy(resistance={'default': 10, 'cryo': 50, 'physical': 30})`，未列出的元素使用 `default`。已装备武器和套装的自动效果由计算器加入，不要手动重复添加。普通 Buff 列表按属性累加，同名不会自动去重。

自定义技能、限定伤害类型或显式反应：

```python
from gi_simulator import Skill, Reaction

custom_skill = Skill(name="自定义冰伤", multiplier=250, element="cryo",
                     scaling_stat="attack", damage_type="skill")
custom_result = calculate_damage(SimulationRequest(
    character=character, weapon=weapon, artifacts=artifacts,
    skill=custom_skill, reaction=Reaction.MELT,
    buffs=[Buff(name="仅战技增伤", damage_bonus=15, damage_types=["skill"])],
))
```

倍率 `250` 表示 250%，缩放属性可选 `attack`、`hp`、`defense`、`elemental_mastery`；伤害类型可选 `normal`、`charged`、`plunge`、`skill`、`burst`。限定伤害类型的 Buff 不用于治疗。单次命中 `reaction` 支持显式蒸发/融化/超激化/蔓激化；`Skill.reaction_damage` 标记直接月/星伤害，与普通攻击类型分开。自动附着使用 `simulate_battle`，独立反应公式使用 `calculate_reaction_damage`，见 [接口与示例](REACTIONS.md)。

单段接口适合指定条件的计算；角色状态变化、命座触发和队伍联动使用下一节的动作接口。

## 4. 队伍动作与连续结算

```python
from gi_simulator import ActionRequest, PartyMember, calculate_action, apply_action_result

request = ActionRequest(
    action=escoffier.cast_burst(level=10),
    party=[
        PartyMember(character=character, weapon=weapon, artifacts=artifacts, constellation=6),
        PartyMember(character=load_character("kaeya")),
    ],
    caster_index=0,
    active_index=0,
    enemy=Enemy(level=90, resistance=10),
)
action_result = calculate_action(request)
request = apply_action_result(request, action_result)
request.action = escoffier.cast_skill_tick()
next_result = calculate_action(request)
request = apply_action_result(request, next_result)
```

- `caster_index` 是施法者，`active_index` 是前台角色；队伍最多四人，角色不能重复。
- 满四人时自动应用元素共鸣，`elemental_resonance=False` 关闭；规则见 [BATTLE.md](BATTLE.md#元素共鸣)。
- `calculate_action()` 不修改输入，返回伤害、治疗、新效果与状态。
- `apply_action_result()` 将增益、命座、角色、装备和生命值状态传给后续动作。只调用 `apply_effects()` 会仅应用增益，不携带其他状态。
- 施放时、命中后、治疗后触发的效果按各自时机生效；后触发的增益不会倒灌到此前的伤害或治疗。

`hit=False` 跳过伤害命中，但不一定取消施放效果或治疗。多段动作可通过 `hit_contexts=[HitContext(hit=True), HitContext(hit=False)]` 指定每段命中，列表长度必须匹配伤害段数；具体角色的额外触发字段见角色文档。

持续效果由 `periodic_effects` 提供后续动作、时长和可能的间隔；调用方在相应时间执行 `effect.action`。`effect.snapshot=True` 表示锁面板：结果里已附带施放时冻结的 `effect.stat_snapshot`，执行每次 tick 时把它赋给 `request.stat_snapshot`；`apply_action_result()` 会清除这个字段，规则见 [BATTLE.md](BATTLE.md#运行和结算顺序)。`interval=None` 表示没有提供间隔，不能据此计算自动攻击频率。动作结果的 `followups` 如需执行，应逐项使用 `make_followup_request()` 构造请求，并在每次执行后应用结果；它不会自动执行追加攻击。

## 5. 命座、天赋等级与说明数据

```python
from gi_simulator import load_constellations, load_skill_parameters

print(load_constellations("escoffier")["c2"]["description"])
print(load_skill_parameters("escoffier", level=10))
final_level_action = escoffier.cast_burst(level=13, level_mode="final")
```

`constellation` 接受整数 0～6，放在 `PartyMember` 或 `SimulationRequest` 上。省略时读取 Enka 已解锁命座；本地加载角色默认零命。

参数查询统一使用角色 `DEFINITION` 中的声明。伤害倍率来自 `components`，治疗等额外参数来自 `extra_parameters`；角色结算可通过 `named_parameter()` 读取同一映射。导出键直接使用组件名和额外参数名，多段伤害分别导出；新增角色参数无需修改通用读取器。

角色技能的 `level` 默认是基础等级，命座加级自动处理；已经包含加级时传 `level_mode="final"`。手工 `Skill`/`Healing` 直接使用给定倍率。`load_skill_parameters()` 返回小数比例，例如 `1.5` 表示 150%，传给倍率参数前需要乘 100。

命座次数和特殊资格不由独立伤害接口自动推进，使用动作接口及对应角色状态；见各角色文档。

## 6. 独立治疗与实际血量

```python
from gi_simulator import Healing, HealingRequest, calculate_healing

parameters = load_skill_parameters("escoffier", level=10)
healing_result = calculate_healing(HealingRequest(
    caster=character,
    target=load_character("kaeya"),
    caster_weapon=weapon,
    caster_artifacts=artifacts,
    healing=Healing(name="爆发治疗", multiplier=parameters["burst_heal_percent"] * 100,
                    flat=parameters["burst_heal_flat"]),
    caster_buffs=[Buff(name="治疗加成", healing_bonus=20)],
    target_buffs=[Buff(name="受治疗加成", incoming_healing_bonus=10)],
))
print(healing_result.amount)
```

独立治疗只返回理论治疗量，不产生角色或武器的治疗后触发。启用实际血量结算时，用队伍动作：

```python
from gi_simulator import initialize_health

health_request = initialize_health(request, ratios={"escoffier": 0.5})
health_request.action = escoffier.cast_burst()
health_result = calculate_action(health_request)
names = {member.character.id: member.character.name for member in health_request.party}
for event in health_result.health_events:
    print(names[event.target_id], event.before, event.after, event.effective, event.overflow)
health_request = apply_action_result(health_request, health_result)
```

`ratios` 按角色英文键或 ID 指定生命比例，未指定者默认满血。`healings` 保留理论治疗量，`health_events` 区分实际变化与溢出；结果中 `health_states` 保存各角色血量。生命值上限变化按保持生命比例同步，不作为新的治疗或扣血事件。

外部伤害也可显式注入：

```python
from gi_simulator import HealthChange, apply_health_changes

health_request, events, effects = apply_health_changes(health_request, [
    HealthChange(source_id="escoffier", target_id="escoffier", amount=-1000, reason="damage"),
])
```

`source_id` 和 `target_id` 必须属于队伍，`amount` 为实际输入变化量：伤害/扣血负数，治疗正数。该接口不计算敌方攻击公式；返回的额外效果需由调用方保存和处理。生命值联动及专武资格的具体使用见 [芙宁娜](docs/characters/furina.md)。

## 7. 装备条件、切人与效果到期

队伍计算根据实际前台自动判断装备条件。切换前台使用：

```python
from gi_simulator import switch_active_member
from gi_simulator import get_equipment_state

request, switch_events = switch_active_member(request, 1)
request.action = escoffier.cast_skill_tick()
backstage_result = calculate_action(request)
request = apply_action_result(request, backstage_result)
request, switch_events = switch_active_member(request, 0)
# 调用方确认登场两秒已经结束后：
get_equipment_state(request, "escoffier").effect('artifact:goldentroupe').recent_switch = False
```

切人不会改变施法者或动作，不会自动执行攻击；切到当前角色不会刷新窗口。直接赋值 `active_index` 只适合构造前后台快照，不产生切人事件。

以黄金剧团四件为例：前台登场超过两秒为 45% 战技增伤，后台或登场两秒内为 70%。这部分已自动处理，不再手动补 25% Buff。

装备状态按持有者保存，入口对应如下：

| 计算入口 | 状态参数 |
| --- | --- |
| 单段伤害 `SimulationRequest` | `equipment_state` |
| 队伍动作 `ActionRequest` | 输入 `equipment_states={"escoffier": state}`，读取 `get_equipment_state(request, "escoffier")` |
| 独立治疗 `HealingRequest` | `caster_equipment_state`、`target_equipment_state` |

构造独立“刚登场”快照：

```python
from gi_simulator import EquipmentState, GoldenTroupeState

state = EquipmentState(effects={'artifact:goldentroupe': GoldenTroupeState(recent_switch=True)})
snapshot_result = calculate_damage(SimulationRequest(
    character=character, weapon=weapon, artifacts=artifacts,
    skill=escoffier.skill_tick(), equipment_state=state,
))
```

**没有自动时钟。** 调用方负责持续时间、冷却资格和到期清除：

| 效果类型 | 到期操作 |
| --- | --- |
| 普通持续 `AppliedEffect` | 从成员 `buffs` 或 `enemy_buffs` 删除对应来源/效果 |
| 黄金剧团登场窗口 | `state.effect('artifact:goldentroupe').recent_switch = False` |
| 苍耀窗口 | `state.effect('weapon:azurelight').active = False` |
| 深廊终曲某类禁用窗口 | 将 `state.effect('artifact:finaleofthedeepgalleries').normal_blocked` 或 `burst_blocked` 设为 `False` |
| 静水增伤/生命窗口 | `expire_splendor(request, "furina", "skill"或"hp")`，接收返回的新请求 |
| 角色专属效果 | 使用角色文档中的状态字段或到期助手 |

`EquipmentState.energy` 保存调用方提供的当前能量，用于条件判断。同一装备的不同持有者状态互不共享。自定义战技动作需通过 `cast_type="skill"` 明确施放事件，单纯 `damage_type="skill"` 不代表重新施放。



## 8. 输出、日志和保存配置

```python
print(next_result.damages[0].to_display_json())
print("\n".join(next_result.buff_log))
logged_result = calculate_action(request, print_buffs=True)

from gi_simulator import ArtifactBuild, WeaponBuild
restored_artifacts = ArtifactBuild.model_validate_json(artifacts.model_dump_json())
restored_weapon = WeaponBuild.model_validate_json(weapon.model_dump_json())
```

伤害结果提供 `non_critical`、`critical`、`expected` 和 `breakdown`。动作结果还包含 `healings`、`applied_effects`、`periodic_effects`、`state_events`、`followups` 和状态快照。

`calculate_action()` 默认不打印，`buff_log` 始终可读取；`print_buffs=True` 打印每段伤害和治疗实际使用的增益，以及状态变化、新效果和回能事件。基础面板与武器基础属性不作为 Buff 重复列出。

战斗日志支持 `BattleRequest.log_mode="attacks"`，只记录每段对敌伤害和实际使用的 Buff，包含独立反应伤害。JSON 保存这些记录，`result.format_attacks()` 返回可读文本；运行配置可用 `text` 指定文本文件。`full` 保留完整事件，`none` 关闭事件日志；不填写 `log_mode` 时保持旧 `detailed_log` 行为。详见 [攻击日志配置与示例](BATTLE.md#只看攻击与本击-buff)。

普通伤害结果的 `buff_usages` 和反应贡献者的同名字段保存独立 `BuffUsage` 快照，包含来源、受益角色、实际字段值与锁定/实时标记；不会读取命中后的状态来回填。基础面板、武器基础属性和圣遗物主副词条不重复列出，装备被动与套装增益保留。旧结果缺少快照时显示“Buff 明细未记录”。

日志生成、角色名称显示和运行追踪统一在 `engine/action_log.py` 中实现；`models/trace.py` 定义 `TraceEntry`、`BuffOrigin` 和 `BuffUsage`。

`to_display_json()`/`to_display_dict()` 用于阅读；`model_dump()` 是原始结构。保存武器和圣遗物配置使用 `model_dump_json()`，不要拿包含额外说明字段的展示摘要反向构造配置。

## 9. 运行角色示例

```bash
python -m examples.escoffier
python -m examples.skirk
python -m examples.furina
python -m examples.vodyanitsa
```

角色机制：[爱可菲](docs/characters/escoffier.md) · [丝柯克](docs/characters/skirk.md) · [芙宁娜](docs/characters/furina.md) · [沃雅妮莎](docs/characters/vodyanitsa.md) · [申鹤](docs/characters/shenhe.md) · [茜特菈莉](docs/characters/citlali.md) · [夜兰](docs/characters/yelan.md) · [行秋](docs/characters/xingqiu.md) · [枫原万叶](docs/characters/kaedeharakazuha.md) · [奥黛塔](docs/characters/odette.md) · [桑多涅](docs/characters/sandrone.md) · [薇斯纳](docs/characters/vesna.md) · [法尔伽](docs/characters/varka.md) · [砂糖](docs/characters/sucrose.md) · [神里绫华](docs/characters/kamisatoayaka.md) · [珊瑚宫心海](docs/characters/sangonomiyakokomi.md) · [香菱](docs/characters/xiangling.md) · [班尼特](docs/characters/bennett.md) · [伊涅芙](docs/characters/ineffa.md) · [菲林斯](docs/characters/flins.md) · [爱诺](docs/characters/aino.md) · [菈乌玛](docs/characters/lauma.md) · [哥伦比娅](docs/characters/columbina.md) · [雷电将军](docs/characters/raidenshogun.md) · [纳西妲](docs/characters/nahida.md) · [妮露](docs/characters/nilou.md) · [白术](docs/characters/baizhu.md) · [久岐忍](docs/characters/kukishinobu.md)、[玛拉妮](docs/characters/mualani.md)、[夏沃蕾](docs/characters/chevreuse.md)、[菲谢尔](docs/characters/fischl.md)、[艾尔海森](docs/characters/alhaitham.md)、[阿蕾奇诺](docs/characters/arlecchino.md)、[达达利亚](docs/characters/tartaglia.md)、[莱欧斯利](docs/characters/wriothesley.md)、[克洛琳德](docs/characters/clorinde.md)、[八重神子](docs/characters/yaemiko.md)、[恰斯卡](docs/characters/chasca.md)、[欧洛伦](docs/characters/ororon.md)、[娜维娅](docs/characters/navia.md)、[基尼奇](docs/characters/kinich.md)、[艾梅莉埃](docs/characters/emilie.md)、[尼可](docs/characters/nicole.md)、[塔利雅](docs/characters/dahlia.md)、[蓝砚](docs/characters/lanyan.md)、[兹白](docs/characters/zibai.md)、[莉奈娅](docs/characters/linnea.md)、[卡齐娜](docs/characters/kachina.md)、[瓦列里](docs/characters/valeriy.md)、[米提亚](docs/characters/mitya.md)、[洛恩](docs/characters/lohen.md)、[奈芙尔](docs/characters/nefer.md)、[叶洛亚](docs/characters/illuga.md)、[雅珂达](docs/characters/jahoda.md)、[阿罗夏](docs/characters/alyosha.md)、[布伦妮](docs/characters/prune.md) · [琴](docs/characters/jean.md) · [迪卢克](docs/characters/diluc.md) · [刻晴](docs/characters/keqing.md) · [可莉](docs/characters/klee.md) · [莫娜](docs/characters/mona.md) · [七七](docs/characters/qiqi.md) · [温迪](docs/characters/venti.md) · [阿贝多](docs/characters/albedo.md) · [魈](docs/characters/xiao.md) · [优菈](docs/characters/eula.md) · [宵宫](docs/characters/yoimiya.md) · [埃洛伊](docs/characters/aloy.md) · [荒泷一斗](docs/characters/aratakiitto.md) · [神里绫人](docs/characters/kamisatoayato.md) · [梦见月瑞希](docs/characters/yumemizukimizuki.md) · [提纳里](docs/characters/tighnari.md) · [赛诺](docs/characters/cyno.md) · [流浪者](docs/characters/wanderer.md) · [迪希雅](docs/characters/dehya.md) · [林尼](docs/characters/lyney.md) · [闲云](docs/characters/xianyun.md) · [千织](docs/characters/chiori.md) · [瓦雷莎](docs/characters/varesa.md) · [希格雯](docs/characters/sigewinne.md) · [杜林](docs/characters/durin.md) · [芭芭拉](docs/characters/barbara.md) · [安柏](docs/characters/amber.md) · [凯亚](docs/characters/kaeya.md) · [丽莎](docs/characters/lisa.md) · [诺艾尔](docs/characters/noelle.md) · [雷泽](docs/characters/razor.md) · [米卡](docs/characters/mika.md) · [罗莎莉亚](docs/characters/rosaria.md) · [迪奥娜](docs/characters/diona.md) · [北斗](docs/characters/beidou.md) · [重云](docs/characters/chongyun.md) · [云堇](docs/characters/yunjin.md) · [辛焱](docs/characters/xinyan.md) · [嘉明](docs/characters/gaming.md) · [烟绯](docs/characters/yanfei.md) · [凝光](docs/characters/ningguang.md) · [瑶瑶](docs/characters/yaoyao.md) · [托马](docs/characters/thoma.md) · [九条裟罗](docs/characters/kujousara.md) · [早柚](docs/characters/sayu.md) · [五郎](docs/characters/gorou.md) · [绮良良](docs/characters/kirara.md) · [鹿野院平藏](docs/characters/shikanoinheizou.md) · [伊法](docs/characters/ifa.md) · [伊安珊](docs/characters/iansan.md) · [菲米尼](docs/characters/freminet.md) · [琳妮特](docs/characters/lynette.md) · [夏洛蒂](docs/characters/charlotte.md) · [柯莱](docs/characters/collei.md) · [多莉](docs/characters/dori.md) · [坎蒂丝](docs/characters/candace.md) · [卡维](docs/characters/kaveh.md) · [赛索斯](docs/characters/sethos.md) · [莱依拉](docs/characters/layla.md) · [珐露珊](docs/characters/faruzan.md) · [旅行者（风）](docs/characters/traveleranemo.md) · [旅行者（岩）](docs/characters/travelergeo.md) · [旅行者（雷）](docs/characters/travelerelectro.md) · [旅行者（草）](docs/characters/travelerdendro.md) · [旅行者（水）](docs/characters/travelerhydro.md) · [旅行者（火）](docs/characters/travelerpyro.md) · [旅行者（冰）](docs/characters/travelercryo.md)。示例代码位于 `examples/` 对应角色文件中。

丝柯克示例直接修改文件顶部的 `CONSTELLATION`（命座）、`REFINEMENT`（武器精炼）和 `PRINT_BUFFS`（日志开关），无需命令行参数。爱可菲、丝柯克和沃雅妮莎示例通过 `calculate_action(..., print_buffs=True)` 的公共入口输出动作日志；爱可菲示例同时保留伤害与治疗对照表，芙宁娜示例输出气氛值、伤害和生命变化摘要。

## 10. 属性快照与角色状态

队伍角色状态统一放在 `character_states[角色ID]`；爱可菲使用 `EscoffierState`。
使用 `apply_action_result()` 传递完整结果。命座报告只描述本次消耗，不保存持续状态。

需要独立读取面板时，使用 `gi_simulator.engine.stats.resolve_combat_stats()`；
返回快照的 `stats` 是面板，`buffs` 是实际使用的修正，`totals` 是汇总。
该入口统一加入装备效果；底层 `resolve_stats()` 只处理传入修正与装备基础属性。
治疗日志使用计算时的施法者与目标快照，并显示额外治疗倍率。


角色专属动作输入使用 `character_inputs[角色ID]`，装备动作输入使用
`equipment_inputs[持有者ID]["weapon:武器键"或"artifact:套装键"]`。
逐段输入放在 `HitContext` 的同名容器中，`apply_action_result()` 会清空一次性资格。
装备状态放在 `EquipmentState.effects[装备键]`；`state.effect(装备键)` 可显式创建默认状态槽。
按英文键读取状态与报告：

```python
from gi_simulator import (
    get_character_state, get_equipment_state, get_health_state, get_character_report,
)

state = get_character_state(request, "escoffier")
report = get_character_report(action_result, "escoffier")
```

状态助手可读取 `ActionRequest` 或 `ActionResult`，报告助手读取 `ActionResult`。它们返回现有对象，未初始化的状态或未产生的报告抛出 `KeyError`。底层字典仍以整数 ID 为键，直接下标访问时使用 ID；输入可写 `character_states={"escoffier": state}`。沃雅妮莎星扩散修正可用 `get_character_report(result, "vodyanitsa").stellar_modifiers` 读取。

角色数据与战斗机制分开管理：`get_character_identity("kaeya")` 查询身份，`load_character("kaeya")` 加载基础面板，均不要求技能注册。内置机制的身份集中声明；注册项和技能定义通过 `for_character()` 引用同一身份，动作由 `CharacterDefinition.action()` 构造。只有实现了专属机制的角色才需要注册。
