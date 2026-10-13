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
    skill=Skill(name="元素战技", multiplier=2.5, element=enka_character.element),
    enemy=Enemy(level=90, resistance=0.1),
)
result = calculate_damage(request)
```

角色和技能配置分别保存在 `src/gi_simulator/data/characters.json` 和 `src/gi_simulator/data/skills.json`。`load_character("sample_pyro")` 会用 Pydantic 校验角色 JSON，并转换为 Enka 的 `Character` 模型；`load_skill("sample_pyro_skill")` 会校验并加载技能模型。示例从这两个文件加载角色与技能，不会请求 Enka 服务。百分比属性用小数表示，例如 `0.466` 表示 46.6%。当前支持攻击、生命、防御、元素精通、暴击、全伤、物伤和火伤属性。
