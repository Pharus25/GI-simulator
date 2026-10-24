# GI Simulator

原神单次伤害计算工具，可计算未暴击伤害、暴击伤害和期望伤害。

## 快速开始

需要 Python 3.12 或更高版本。请在项目根目录中，使用同一个 Python 环境执行以下命令：

```bash
python -m pip install -e .
python scripts/update_game_data.py
python -m examples.single_hit
```

首次使用必须先下载数据。示例使用爱可菲的普通攻击第一段计算伤害。

## 更新数据

更新 Enka 库、Enka 原神资源和最新 genshin-db 数据：

```bash
python scripts/update_game_data.py
```

只更新 genshin-db 数据：

```bash
python scripts/update_game_data.py --skip-enka
```

更新前请关闭正在运行的模拟。数据下载需要网络连接；运行伤害计算时使用本地数据。

genshin-db 数据默认保存在 `assets/genshindb/`，Enka 资源保存在运行目录下的 `.enka_py/assets/`。首次克隆或删除这些数据后，需要重新运行更新命令。

如需指定 genshin-db 版本，用完整的 40 位提交 SHA 替换下面的占位符：

```bash
python scripts/update_game_data.py --genshindb-ref <SHA> --skip-enka
```

如需更换 genshin-db 数据目录，在 PowerShell 中设置后再运行更新或计算：

```powershell
$env:GI_SIMULATOR_ASSETS = 'D:\GI-assets'
python scripts/update_game_data.py --skip-enka
```

此时数据保存在 `D:\GI-assets\genshindb/`。后续运行时也需设置该环境变量。

## 计算伤害

```python
from gi_simulator import (
    Buff, Enemy, SimulationRequest, Team,
    calculate_damage, load_character,
)
from gi_simulator.skills import escoffier

character = load_character("escoffier", level=90, ascension=6)
skill = escoffier.normal_attack_1(level=10)

result = calculate_damage(SimulationRequest(
    character=character,
    skill=skill,
    team=Team(buffs=[Buff(name="攻击力加成", flat_attack=1000)]),
    enemy=Enemy(level=90, resistance=10),
))

print(result.to_display_json())
```

`resistance=10` 表示敌人抗性为 10%，`flat_attack=1000` 表示增加 1000 点攻击力。无需额外增益时，可省略 `team`。

## 选择角色和技能

角色可以使用英文键或角色 ID。默认角色等级为 90，突破阶段为 6：

```python
character = load_character("escoffier")
ayaka = load_character("10000002", level=80, ascension=6)
```

加载的角色不含武器、圣遗物和队伍增益，需要在计算时提供相应加成。也可以将已有的 `enka.models.gi.Character` 传入 `SimulationRequest`。

目前提供爱可菲的技能接口，技能等级默认为 10，可指定 1～15 级。在编辑器中输入 `escoffier.` 可以查看和补全可用技能：

```python
skill = escoffier.normal_attack_1(level=10)  # 普攻第一段
skill = escoffier.skill_initial(level=10)    # 战技初始伤害
skill = escoffier.skill_tick(level=10)       # 战技持续伤害的一段
skill = escoffier.burst(level=10)            # 元素爆发
```

每次计算对应一个伤害段。技能的持续攻击、天赋、命座和 Buff 不会自动触发。

也可以手动指定技能，`multiplier=250` 表示 250% 倍率：

```python
from gi_simulator import Skill

skill = Skill(name="自定义技能", multiplier=250, element="ice")
```

读取爱可菲指定等级的技能参数：

```python
from gi_simulator import load_skill_parameters

parameters = load_skill_parameters("escoffier", level=10)
print(parameters)
```

返回的倍率为小数比例，例如 `1.5` 表示 150%。可以读取治疗系数，目前尚不支持计算治疗量。

## 查看结果

```python
print(result.non_critical)       # 未暴击伤害
print(result.critical)           # 暴击伤害
print(result.expected)           # 期望伤害
print(result.to_display_json())  # 完整结果，适合阅读
```

`to_display_json()` 将暴击率、暴击伤害和技能倍率显示为百分比，其他乘区和伤害显示为数值。需要字典时使用 `to_display_dict()`；需要原始数值时使用 `model_dump()`。
