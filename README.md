# GI Simulator

原神伤害与治疗计算工具，可计算未暴击伤害、暴击伤害、期望伤害和理论治疗量。

## 快速开始

需要 Python 3.12 或更高版本。请在项目根目录中，使用同一个 Python 环境执行以下命令：

```bash
python -m pip install -e .
python scripts/update_game_data.py
python -m examples.single_hit
```

首次使用必须先下载数据。示例使用爱可菲的普通攻击第一段计算伤害。

运行独立治疗和技能施放示例：

```bash
python -m examples.healing
python -m examples.skill_action
```

`healing` 演示一次治疗量计算；`skill_action` 演示爱可菲爆发的伤害、全队治疗、减抗应用，以及后续攻击和单次持续治疗。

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
    Buff, Enemy, SimulationRequest,
    calculate_damage, load_character,
)
from gi_simulator.skills import escoffier

character = load_character("escoffier", level=90, ascension=6)
skill = escoffier.normal_attack_1(level=10)

result = calculate_damage(SimulationRequest(
    character=character,
    skill=skill,
    buffs=[Buff(name="攻击力加成", flat_attack=1000)],
    enemy=Enemy(level=90, resistance=10),
))

print(result.to_display_json())
```

`resistance=10` 表示敌人抗性为 10%，`flat_attack=1000` 表示增加 1000 点攻击力。无需额外增益时，可省略 `buffs`。

`buffs` 接收本次伤害生效的所有增益和减益。数量较多时，可按来源分组后合并：

```python
weapon_buffs = [Buff(name="武器效果", attack_percent=20)]
talent_buffs = [Buff(name="天赋效果", damage_bonus=15)]
buffs = [*weapon_buffs, *talent_buffs]
```

将合并后的列表传给 `SimulationRequest(buffs=buffs, ...)`。请只加入已满足触发条件的效果；列表中的效果会累加，同名 Buff 不会自动去重。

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

上述接口每次计算一个伤害段，需要自行提供生效的 Buff。爱可菲的伤害、治疗和突破天赋组合计算见下方“施放技能与治疗”。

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

返回的倍率为小数比例，例如 `1.5` 表示 150%。

## 施放技能与治疗

爱可菲的技能施放接口支持普攻、重击、下落攻击，以及零命点按战技、爆发、战技单次持续攻击和天赋单次持续治疗。队伍需包含施放者，最多 4 人，同一角色不能重复。突破天赋按角色的突破阶段启用。

统一从 `gi_simulator.skills` 导入角色：`burst()`、`skill_initial()`、`skill_tick()` 返回单段伤害；`cast_burst()`、`cast_skill()`、`cast_skill_tick()` 返回包含天赋效果的动作，传给 `calculate_action()`。`recovery_tick()` 用于一次持续治疗。

```python
from gi_simulator import (
    ActionRequest, Buff, Enemy, PartyMember,
    apply_effects, calculate_action, load_character,
)
from gi_simulator.skills import escoffier

request = ActionRequest(
    action=escoffier.cast_burst(level=10),
    party=[
        PartyMember(
            character=load_character("escoffier"),
            buffs=[Buff(name="攻击力加成", flat_attack=1000)],
        ),
        PartyMember(character=load_character("barbara")),
        PartyMember(character=load_character("kaeya")),
        PartyMember(character=load_character("xingqiu")),
    ],
    caster_index=0,  # 爱可菲在列表中的位置
    active_index=1,  # 当前场上角色为芭芭拉
    enemy=Enemy(level=90, resistance=10),
    enemy_buffs=[],
    hit=True,
)
action_result = calculate_action(request)
print(action_result.damages[0].to_display_json())
for item in action_result.healings:
    print(request.party[item.target_index].character.name, item.healing.amount)
for effect in action_result.applied_effects:
    print(effect.buff.name, effect.duration)
```

爆发会计算一次冰伤和全队治疗。突破四后，命中会根据冰水角色总数产生水冰减抗。`hit=False` 时没有伤害和命中减抗，仍有爆发治疗及突破一的持续治疗效果。

`action_result.applied_effects` 是本次新施加的效果，不会计入触发它的这一击。显式应用后，再计算一次战技持续攻击：

```python
next_request = apply_effects(request, action_result.applied_effects)
next_request.action = escoffier.cast_skill_tick(level=10)
next_result = calculate_action(next_request)
print(next_result.damages[0].to_display_json())
```

`apply_effects()` 返回独立的新请求，原请求保持不变。同来源、同目标的同一效果再次应用会刷新，不重复叠加。普通 `Buff` 仍按列表累加。效果到期后，请自行从对应成员的 `buffs` 或 `enemy_buffs` 中移除。

计算一次持续治疗：

```python
next_request.action = escoffier.recovery_tick()
healing = calculate_action(next_request).healings[0]
print(healing.target_index, healing.healing.amount)
```

持续治疗使用这次请求中爱可菲的攻击力，治疗 `active_index` 指定的角色。请在效果有效时调用；程序不会验证此前是否施放了爆发。`action_result.periodic_effects` 提供持续时间、间隔和后续动作，持续治疗为 9 秒、每 1 秒一次，战技持续攻击间隔未提供时为 `None`。程序不自动推进时间或统计整段总伤害、总治疗。

给施放者添加 `Buff(name="治疗加成", healing_bonus=20)` 可提高治疗量；给受治疗者添加 `Buff(name="受治疗加成", incoming_healing_bonus=20)` 可提高该角色收到的治疗量。结果为理论治疗量，不扣除满血或溢出的部分。

已有减抗也可用于其他角色的单段伤害计算：

```python
from gi_simulator import SimulationRequest, Skill, active_buffs, calculate_damage

member = next_request.party[1]
damage = calculate_damage(SimulationRequest(
    character=member.character,
    skill=Skill(name="水伤", multiplier=100, element="water"),
    buffs=[*active_buffs(member.buffs), *active_buffs(next_request.enemy_buffs)],
    enemy=next_request.enemy,
))
print(damage.to_display_json())
```

水冰减抗只影响水伤和冰伤。目前不计算命座、烹饪、自动元素附着和自动反应。

普攻、重击和下落攻击也可以通过同一个请求计算：

```python
request.action = escoffier.cast_normal_attack_3(level=10)
attack_result = calculate_action(request)
for index, damage in enumerate(attack_result.damages, 1):
    print(f"第 {index} 次命中：{damage.expected:.2f}")
print("本段期望伤害合计：", sum(d.expected for d in attack_result.damages))
```

可选动作：

- `cast_normal_attack_1()`、`cast_normal_attack_2()`、`cast_normal_attack_3()`：普攻各段；第三段按顺序返回两次伤害。
- `cast_charged_attack()`：一次重击。
- `cast_plunge_collision()`：下坠期间一次碰撞伤害。
- `cast_low_plunge()`、`cast_high_plunge()`：低空、高空落地伤害，不自动包含碰撞。

这些动作使用普攻天赋等级，不消耗体力、不自动衔接下一段，也不会触发爱可菲的水冰减抗。`hit=False` 会让整个动作的所有伤害都视为未命中。

## 查看结果

```python
print(result.non_critical)       # 未暴击伤害
print(result.critical)           # 暴击伤害
print(result.expected)           # 期望伤害
print(result.to_display_json())  # 完整结果，适合阅读
```

`to_display_json()` 将暴击率、暴击伤害和技能倍率显示为百分比，其他乘区和伤害显示为数值。需要字典时使用 `to_display_dict()`；需要原始数值时使用 `model_dump()`。
