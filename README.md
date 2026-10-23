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

角色和技能配置分别保存在 `src/gi_simulator/data/characters.json` 和 `src/gi_simulator/data/skills/<角色>.json`。`load_character("escoffier")` 会用 Pydantic 校验角色 JSON，并转换为 Enka 的 `Character` 模型；`escoffier.normal_attack_1()` 会校验并加载技能模型。示例从这两个文件加载角色与技能，不会请求 Enka 服务。角色配置、技能倍率、Buff 和敌人抗性中的百分比都用百分数输入，例如攻击加成 `40` 表示 40%、技能倍率 `250` 表示 250%、敌人抗性 `10` 表示 10%、暴击伤害 `150` 表示 150%。Enka 原生 `Character.stats` 的属性仍遵循 Enka 格式，数值为小数比例。

### 技能补全与新增角色

写代码时推荐使用角色模块，输入 `escoffier.` 即可由编辑器补全该角色的技能；函数提示包含技能中文描述和 `level` 参数：

```python
from gi_simulator.skills import escoffier

normal = escoffier.normal_attack_1(level=10)
skill_tick = escoffier.skill_tick(level=10)
burst = escoffier.burst(level=10)
```

省略 `level` 时采用技能配置的 `default_level`（默认 10）。角色技能函数返回 `Skill` 模型；手填倍率的技能仅支持省略等级。

新增角色的步骤：

1. 在 `src/gi_simulator/data/skills/<角色>.json` 添加技能映射，格式参考 `escoffier.json`。键使用 `<角色>_<技能>`，例如 `escoffier_skill_tick`。角色名和技能名使用小写英文字母开头、仅含小写字母、数字和下划线的 Python 标识符，不能是 Python 关键字。
2. 填写名称、元素、缩放属性，以及 `source_parameter` 或手填 `multiplier`。使用来源路径时，需先将对应倍率数据导入 `upstream.json`；生成接口不会自动下载新角色的数据。
3. 运行生成命令，并将 JSON 和生成文件一起提交：

```bash
python scripts/generate_skill_api.py
python scripts/generate_skill_api.py --check
```

生成器维护 `src/gi_simulator/skills/` 下的角色模块和模块导出，不要手动编辑这些生成文件。`--check` 不修改文件，生成结果与配置不一致时返回失败；测试套件也会检查同步状态。生成的真实 Python 函数及包内 `py.typed` 支持源码开发和安装后的静态补全。

### 角色自身属性

角色属性不包含武器、圣遗物、共鸣或天赋效果。配置 `source_key` 时，从本地上游快照按 `level` 和 `ascension` 自动计算基础属性及突破加成；不配置 `source_key` 时，仍支持手填 `stats`，但无法自动换算等级。下表为手填模式的字段规则。

| 字段 | 含义 | 省略时的计算默认值 |
| --- | --- | --- |
| `base_attack` | 角色基础攻击力，不含武器 | 0，建议填写 |
| `base_hp` | 角色基础生命值 | 0，建议填写 |
| `base_defense` | 角色基础防御力 | 0，建议填写 |
| `attack_percent` | 突破攻击力加成（%） | 0 |
| `hp_percent` | 突破生命值加成（%） | 0 |
| `defense_percent` | 突破防御力加成（%） | 0 |
| `elemental_mastery` | 角色自身及突破元素精通 | 0 |
| `crit_rate` | 初始暴击率 + 突破加成（%） | 5 |
| `crit_damage` | 初始暴击伤害 + 突破加成（%） | 50 |
| `energy_recharge` | 初始充能效率 + 突破加成（%） | 100 |
| `healing_bonus` | 突破治疗加成（%） | 0 |
| `physical_damage_bonus` | 突破物理伤害加成（%） | 0 |
| `fire_damage_bonus` | 突破火元素伤害加成（%） | 0 |
| `water_damage_bonus` | 突破水元素伤害加成（%） | 0 |
| `wind_damage_bonus` | 突破风元素伤害加成（%） | 0 |
| `electro_damage_bonus` | 突破雷元素伤害加成（%） | 0 |
| `grass_damage_bonus` | 突破草元素伤害加成（%） | 0 |
| `ice_damage_bonus` | 突破冰元素伤害加成（%） | 0 |
| `rock_damage_bonus` | 突破岩元素伤害加成（%） | 0 |

无需填写所有字段。百分比突破加成单独记录，不要乘入三个基础属性。充能效率填写总值，例如突破增加 32% 时填 `132`，没有加成时填 `100` 或省略。加载后，百分数统一转换为 Enka 的小数比例。

`energy_recharge`、`healing_bonus` 和 `physical_damage_bonus` 可通过 `resolve_stats` 读取。物理伤害加成参与 `Element.NONE` 技能的增伤计算，不影响元素伤害；充能效率和治疗加成目前只供属性读取，模拟器尚无充能循环或治疗量计算。

### Enka + gcsim 数据接入

项目附带 `src/gi_simulator/data/upstream.json` 离线快照，运行模拟不联网：

- Enka：154 条角色/形态记录，含中文名称、ID、元素、武器类型、初始属性、突破加成和技能 ID。
- gcsim：成长曲线、角色曲线对应关系，以及爱可菲的 1～15 级技能参数。
- 爱可菲的真实角色 ID 为 `10000112`，默认 90 级、突破阶段 6；技能默认等级 10。
- 成长曲线数字编号与 gcsim 枚举编号不同。导入器通过两边共有的角色核对映射，并拒绝冲突。

```python
from gi_simulator import load_character, load_skill_parameters
from gi_simulator.skills import escoffier

character = load_character("escoffier", level=90, ascension=6)
# 也可直接使用 Enka 角色 ID；不同形态必须使用完整键。
ayaka = load_character("10000002", level=80, ascension=6)
traveler = load_character("10000005-501", level=90, ascension=6)

normal = escoffier.normal_attack_1(level=10)
skill_tick = escoffier.skill_tick(level=10)
burst = escoffier.burst(level=10)
parameters = load_skill_parameters("escoffier", level=10)
# 原始参数保持小数比例：burstHealPer=3.096576、burstHealFlat=2372.936。
```

角色基础三维按 `初始值 × 等级成长倍率 + 该突破阶段累计加成` 计算，保留原始精度。`80, 5` 表示 80/80，`80, 6` 表示 80/90；不合法的等级和突破组合会报错。缺省充能效率为 100%。

`data/skills/escoffier.json` 已映射 12 类爱可菲伤害段：普攻第一、二段，第三段的两次命中，重击，下落期间伤害、低空/高空下落冲击，战技初始、持续单次、始基力和爆发伤害。`source_parameter` 指向原始参数路径，自动按技能等级选值并转换单位。手填 `multiplier` 的旧格式仍受支持，但不支持指定技能等级。

原始倍率与治疗系数已接入，持续攻击次数、命座、天赋减抗、治疗计算等机制没有自动执行。第三段两次命中分别计算，持续战技技能只代表一次命中；技能等级需显式包含命座等提供的额外等级。其他角色可以加载自身属性，其技能映射尚未导入。

更新快照（需安装项目依赖并联网）：

```bash
python scripts/update_game_data.py
# 升级数据版本时，必须使用完整的 40 位 Git 提交 SHA：
python scripts/update_game_data.py --enka-ref <SHA> --gcsim-ref <SHA>
```

默认提交固定在脚本中；快照记录所有来源 URL 与 SHA-256。数据下载、解析和角色属性验证完成后才替换旧快照；格式变化会报错，不会执行下载的 Go 代码。技能源字段变化时，需要同步调整技能映射和导入测试。

来源：[enka-py-assets](https://github.com/seriaati/enka-py-assets)、[gcsim](https://github.com/genshinsim/gcsim)。gcsim 上游版权和许可证副本保留在 `third_party/gcsim/`；当前固定版本的上游许可为 AGPLv3，并保留历史 MIT 声明。
