# GI Simulator

基于 Python 和 Pydantic 的原神单次伤害模拟器。项目采用 `src/` 布局。

## 环境要求

- Python 3.12 或更高版本
- pip

以下命令请在项目根目录（包含 `pyproject.toml` 的目录）中执行。

## 安装项目

开发时推荐使用可编辑安装。代码修改后无需重新安装：

```bash
python -m pip install -e .
```

如果只想普通安装项目包：

```bash
python -m pip install .
```

以上命令会根据 `pyproject.toml` 安装项目及运行依赖，包括 Enka（Enka 自身依赖 Pydantic）。

首次克隆后，先运行 `python scripts/update_game_data.py` 下载资源，再运行示例或测试。下载数据保存在项目根目录的 `assets/`，已加入 `.gitignore`，不随 Git 或安装包分发。

## 安装开发依赖并运行测试

安装项目和开发依赖（包括 pytest）：

```bash
python -m pip install -e ".[dev]"
```

运行全部测试：

```bash
python -m pytest
```

常用的 pytest 命令：

```bash
python -m pytest -v                                      # 显示每项测试
python -m pytest tests/test_damage.py                    # 运行一个测试文件
python -m pytest tests/test_stats.py::test_team_defaults_to_no_buffs
```

## 运行示例

安装项目后，在项目根目录运行：

```bash
python -m examples.single_hit
```

角色和战斗属性直接使用 Enka 的 Pydantic 模型。把 `enka.models.gi.Character` 传给 `SimulationRequest.character` 即可；技能倍率、队伍增益和敌人属性仍需单独提供，因为 Enka 不定义这些模拟场景模型。模拟器不会为了获取角色而请求 Enka 服务。

```python
from gi_simulator import Enemy, SimulationRequest, Skill, calculate_damage

# enka_character 是本地构造或从已保存数据解析出的 enka.models.gi.Character
request = SimulationRequest(
    character=enka_character,
    skill=Skill(name="元素战技", multiplier=250, element=enka_character.element),
    enemy=Enemy(level=90, resistance=10),
)
result = calculate_damage(request)
```

### 直接使用上游角色与技能数据

运行时直接读取 `assets/genshindb/` 中的原始 JSON，不维护另一份角色或技能资料，不生成合并快照：

```text
assets/genshindb/
├── manifest.json                     # 固定版本、来源 URL 和 SHA-256
├── stats/characters.json             # 角色初始属性、突破加成、曲线类型
├── stats/talents.json                # 全部上游角色的高精度天赋数值
├── curve/characters.json             # 等级成长系数
└── ChineseSimplified/
    ├── characters/*.json             # 名称、ID、元素等角色资料
    └── talents/escoffier.json         # 已接入角色的技能名称、标签及说明
```

已删除重复的 `data/characters.json`、`data/skills/escoffier.json` 和 `upstream.json`。角色名称与元素从上游角色记录读取，技能名称从上游天赋名称和参数标签生成，倍率按 `combatN.paramN` 直接读取原始数组；多参数标签使用 `[paramN]` 区分各伤害分量。数组保留原始精度，不解析显示百分数字符串。

```python
from gi_simulator import load_character, load_skill_parameters
from gi_simulator.skills import escoffier

character = load_character("escoffier", level=90, ascension=6)
ayaka = load_character("10000002", level=80, ascension=6)
traveler = load_character("10000005-501", level=90, ascension=6)
skill = escoffier.normal_attack_1(level=10)
burst = escoffier.burst()  # 默认等级 10
parameters = load_skill_parameters("escoffier", level=10)
```

角色可使用 genshin-db 英文键或角色 ID；默认 90 级、突破 6。保留旅行者等角色的 Enka 形态 ID。属性按 `初始属性 × 等级成长系数 + 突破加成` 计算，再转换为 Enka 的 `Character` 和 `FightProp`；枚举与模型保持不变。角色不含武器、圣遗物和队伍增益。

`character_corrections.json` 是单独标注的兼容修正：当前固定上游版本缺少菈乌玛 200、奈芙尔 100 点初始元素精通，因此保留迁移前数值，更新上游时应核对。它不改写任何原始下载文件。

### 技能接口与计算规则

输入 `escoffier.` 可以补全该角色已接入的伤害段。目前包括普攻各击、重击、下落、战技初始及持续伤害、始基力和爆发。`load_skill_parameters` 保留已有语义字段，例如 `burstHealPer` 和 `burstHealFlat`；治疗系数可以读取，但尚无治疗引擎。

`data/skill_rules.py` 只维护模拟器必需的适配规则：Python 函数名、原生参数位置、伤害元素和缩放属性。不重复保存技能名称或等级倍率。上游文字不能自动变成 Buff、叠层、持续攻击和命座逻辑，这些仍需实现。

新增角色技能：

1. 在 `skill_rules.py` 中添加该角色的函数名、`combatN`、`paramN`、伤害元素和缩放属性，依据上游天赋标签核对。
2. 运行更新脚本，自动下载规则中角色的中文天赋 JSON。
3. 运行接口生成器，生成真实 Python 函数以支持编辑器补全。

```bash
python scripts/update_game_data.py
python scripts/generate_skill_api.py
python scripts/generate_skill_api.py --check
```

生成的 `skills/*.py` 不要手动编辑。`--check` 不写文件，生成结果过期时返回失败。新增伤害接口不自动扩展旧的 `load_skill_parameters` 语义别名映射。

### 更新上游数据

更新脚本默认也会通过当前 Python 解释器的 pip 升级 Enka，版本范围读取 `pyproject.toml`（目前为 `enka>=2.6,<3`）。请在项目使用的环境中运行。升级成功后才导入 Enka 相关代码并校验数据；Enka 升级失败会停止更新。若后续数据下载失败，已经升级的 Enka 不会回退。

Enka 库升级成功后，脚本会创建 `GenshinClient` 并调用 `await client.update_assets()`，更新 Enka 的原神资源缓存，然后继续更新 genshin-db。资源更新失败会停止流程；已经升级的库或已更新的缓存不会回退。

只更新 genshin-db 数据时使用 `python scripts/update_game_data.py --skip-enka`，同时跳过 Enka 库升级和资源更新。

默认运行 `python scripts/update_game_data.py` 会自动获取 genshin-db 最新 `main` 提交，不需要手动寻找哈希值。每次更新只查询一次版本，所有文件都使用同一提交 SHA 下载；实际版本记录到 `manifest.json`。查询失败时保留现有数据。“最新”指主分支最新提交，不是 release 标签。

需要复现指定版本时，仍可使用完整的 40 位 Git SHA：

```bash
python scripts/update_game_data.py --genshindb-ref <SHA>
```

更新先下载到临时目录并验证，再逐文件替换正式文件，最后更新清单；下载或校验失败不会修改正式数据。原始 JSON 按字节保存，运行时以 UTF-8 读取。更新时关闭正在运行的模拟，避免替换期间读取到混合版本。`--output <目录>` 可以另存 genshin-db 原始数据。

Enka 资源缓存保存在 `assets/enka/.enka_py/assets/`（保留 Enka 自身的缓存结构）；Enka 库仍由 pip 安装到 Python 环境。可通过环境变量 `GI_SIMULATOR_ASSETS` 指定整个 assets 目录，更新器和模拟器使用相同设置。源码运行默认使用项目根目录下的 assets；普通安装时默认使用当前工作目录下的 assets。手工维护的 `character_corrections.json` 仍保留在源码中并受 Git 管理。

### 输出格式

```python
print(result.to_display_json())
```

暴击率、暴击伤害和技能倍率显示为百分比，其他乘区和伤害仍为数值。`model_dump()` 与 `model_dump_json()` 保持原始数值。

来源：[genshin-db](https://github.com/theBowja/genshin-db)，许可证位于 `third_party/genshin-db/LICENSE`。`third_party/gcsim/` 仅保留历史归属声明，当前运行和更新不再依赖 gcsim 或 enka-py-assets。
