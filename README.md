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

更新内容包含黄金剧团套装、香韵奏者武器数据及武器成长曲线、爱可菲命座描述。它们与角色数据使用同一 genshin-db 版本和下载校验流程，运行计算时不联网。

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

加载的角色不含武器、圣遗物和队伍增益，需要在计算时提供相应配置。武器使用下文的 `weapon` 参数，圣遗物使用 `artifacts` 参数。也可以直接将已有的 `enka.models.gi.Character` 传入 `SimulationRequest`；它的完整面板已包含装备，不应再叠加武器或圣遗物配置。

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

## 配置命座

所有角色均可配置 `constellation=0`～`6`，必须为整数。目前实现爱可菲一至六命的效果，其他角色仅保存配置。配置放在计算请求或队伍成员上，不修改 Enka 角色对象：

```python
from gi_simulator import PartyMember, SimulationRequest, calculate_damage, load_character
from gi_simulator.skills import escoffier

character = load_character('escoffier')
member = PartyMember(character=character, constellation=6)
result = calculate_damage(SimulationRequest(
    character=character,
    constellation=6,
    skill=escoffier.skill_tick(level=10),
))
```

省略命座或传 `None` 时，读取 Enka 中已解锁的命座数；本地加载的角色默认零命。显式配置（包括零命）覆盖该数值，但不会重建 Enka 已导入的最终面板。`load_character` 的参数不变。

爱可菲单段技能与动作接口的 `level` 默认表示基础等级：三命为战技加三级，五命为爆发加三级，上限十五级。爆发初始治疗也同步加级；普通攻击、康复食疗和六命固定倍率不受影响。

```python
escoffier.cast_burst(level=10)                       # 五命后按13级计算
escoffier.cast_burst(level=13, level_mode='final')  # 已包含加级，不再加三
escoffier.burst(level=13, level_mode='final')       # 单段技能同样支持
```

单段技能由其来源信息解析倍率，独立伤害请求中的 `constellation` 负责选择等级。手工 `Skill` 和 `Healing` 使用给定倍率；`load_skill_parameters(level=...)` 仍按指定的最终等级读取参数。队伍条件、持续效果和触发次数通过动作接口计算，独立伤害接口不会自行触发这些效果。

读取命座说明：

```python
from gi_simulator import load_constellations

data = load_constellations('escoffier')  # 也支持角色ID 10000112
print(data['c2']['name'], data['c2']['description'])
```

首版数据接口只支持爱可菲，返回原生 `c1`～`c6` 记录，各含 `name`、`description`、`descriptionRaw`。已有项目首次使用时，先运行 `python scripts/update_game_data.py --skip-enka`。

### 命座触发与次数传递

一命在四人全水冰且爱可菲突破四后，施放战技或爆发时为全队产生十五秒的冰元素暴击伤害加成；对本次施放生效，未命中也会产生。同来源只刷新，不叠加。后续动作仍需用 `apply_effects` 传递增益。

二、四、六命通过 `ConstellationContext` 显式管理。调用方确认持续时间；上下文没有计时器，剩余次数为零表示该效果不可触发。战技和爆发返回初始化后的上下文，以及 `activated_durations` 中本次新激活效果的持续秒数：

```python
from gi_simulator import ActionRequest, calculate_action, apply_effects

request = ActionRequest(party=[member], action=escoffier.cast_skill())
result = calculate_action(request)
request = apply_effects(request, result.applied_effects)
request.constellation_context = result.constellations.context
print(result.constellations.activated_durations)  # 六命时 {'c2': 15, 'c6': 20}
```

每次计算返回独立结果，不修改输入。计算后将 `result.constellations.context` 传入下一次请求；重复计算同一请求不会自动消耗输入中的次数。上下文的 `source_id` 为爱可菲角色 ID，来源必须在队伍中，且配置的命座与突破必须满足对应条件。

| 效果 | 输入与返回规则 |
| --- | --- |
| 二命 | 战技重置 `c2_stacks=5`，有效十五秒。其他前台角色的普通攻击、重击、下落、战技、爆发冰伤消耗一层；使用爱可菲当前攻击力的 240%，添加到伤害基础值，结果见 `breakdown.additive_base_damage`。 |
| 四命 | 爆发重置 `c4_remaining=7`，康复食疗持续十五秒。`c4_mode='none'` 算普通治疗；`'triggered'` 算双倍治疗并消耗一次、实际回能两点；默认 `'expected'` 算单次期望治疗和回能，不消耗实际次数。 |
| 六命 | 战技重置 `c6_remaining=6`。调用 `escoffier.cast_c6_followup()` 前，设 `c6_ready=True`，确认机关仍有效、前台普攻/重击/下落已命中且零点五秒冷却已结束；计算一次 500% 攻击力冰元素战技伤害。 |

结果的 `c2_consumed`、`c4_consumed`、`c6_consumed` 为本次实际消耗；`energy_restored` 为实际回能，`expected_energy` 为期望回能。四命期望概率按当前暴击率限制到 0～100%，每次只计算给定剩余次数下的一次治疗，不能用期望结果代替随机过程的实际次数消耗。次数耗尽时计算普通治疗，强制成功触发会报错。

六命追加攻击发射后就消耗一次，即使该次追加攻击 `hit=False`；此时不产生伤害或命中减抗。输出会清除 `c6_ready`，下一次需重新确认。六命不会重置二命层数或再次触发一命。

二命按单目标、单次命中消耗；多段或多目标请逐次计算并传递剩余层数。没有专属动作模块的队友，可把手工 `Skill` 直接传给 `ActionRequest.action`，伤害归属于 `caster_index` 指定的角色；冰伤需设置正确的 `damage_type`。

效果到期时，由调用方移除对应的 `AppliedEffect`，并将上下文的 `c2_stacks`、`c4_remaining` 或 `c6_remaining` 清零；六命同时清除 `c6_ready`。角色切换后用 `active_index` 表示当前前台。独立伤害中需要手工传入已生效的 Buff；`additive_base_damage` 表示进入增伤等乘区之前的固定基础附加伤害，不是攻击力加成。

完整示例涵盖六命配置、二命队友伤害、四命期望/实际治疗和六命追加攻击：

```bash
python -m examples.constellations
```

### 爱可菲实机对比样例

```bash
python -m examples.escoffier_game_check
python -m examples.escoffier_game_check --cryo-aura
```

样例固定使用100级六命爱可菲、90级精5香韵奏者、黄金剧团4件套、攻击沙/冰伤杯/爆伤头，天赋基础10/10/10，计入命座后10/13/13。圣遗物主副词条合计为生命4780、攻击1197、防御16、暴击率58.3%、暴击伤害135.2%、充能27.9%、冰伤46.6%。攻击1197是已折算的圣遗物总贡献，样例按固定基础攻击等效还原，不重复叠加主词条；这不是对真实副词条分布的反推。

默认敌人110级、物理/冰基础抗性均为10%，可用 `--enemy-level` 和 `--resistance` 修改。队伍选用爱可菲、凯亚、重云、芭芭拉，队友不施放技能、普攻无附魔、无反应。`--cryo-aura` 显式启用敌人冰附着/冻结时的冰共鸣条件暴击率，不影响面板暴击率或四命治疗概率。

输出普通攻击每次命中、前后台战技持续伤害及六命追加伤害、爆发伤害、初始治疗及单次持续治疗；伤害分别列出未暴击、暴击和期望值。分别比较甘美回奏未生效/生效、剧团前台超过2秒/登场2秒内/后台，另列首次未减抗爆发。其余冰伤默认已获得一命加成及55%水冰减抗。各行是独立条件对照，不是一段连续战斗；游戏跳字应对照未暴击或暴击列，输入面板的显示精度可能带来小幅误差。

## 配置武器：香韵奏者

首版支持香韵奏者的基础攻击、暴击伤害副属性及完整被动。武器可以使用中文名、英文键 `"symphonistofscents"`、数字或字符串 ID `13514`；不支持的武器会报错。

```python
from gi_simulator import load_weapon, load_character, SimulationRequest, calculate_damage
from gi_simulator.skills import escoffier

weapon = load_weapon("香韵奏者", level=90, ascension=6, refinement=1)
result = calculate_damage(SimulationRequest(
    character=load_character("escoffier"),
    weapon=weapon,
    skill=escoffier.skill_tick(),
    off_field=True,  # 独立计算时显式指定后台状态，默认 False
))
print(weapon.to_display_json())
print(result.to_display_json())
```

默认武器为90级、突破6、精炼1；可配置1～90级、突破0～6、精炼1～5，等级与突破阶段必须匹配。武器等级独立于角色等级。基础攻击先与角色基础攻击相加，再计算圣遗物、武器被动和其他 Buff 的百分比攻击加成，固定攻击另行相加。计算保留上游精度，不使用展示面板的取整数值。

可同时传入 `weapon` 与 `artifacts`，配置不会修改角色对象。香韵奏者仅能装备给长柄武器角色；已有武器或最终攻击面板的 Enka 角色不能额外配置武器。首版不支持从 Enka 导入或替换武器。

独立治疗使用 `HealingRequest(caster_weapon=weapon, ...)`，可配置 `target_weapon`；前后台状态分别使用 `caster_off_field`、`target_off_field`。该接口只计算本次治疗量，治疗后的武器增益通过队伍动作接口产生：

```python
from gi_simulator import ActionRequest, PartyMember, calculate_action, apply_effects

request = ActionRequest(
    action=escoffier.cast_burst(),
    party=[
        PartyMember(character=load_character("escoffier"), weapon=weapon),
        PartyMember(character=load_character("kaeya")),
    ],
    active_index=0,
)
burst = calculate_action(request)
updated = apply_effects(request, burst.applied_effects)
updated.active_index = 1  # 爱可菲转为后台，额外攻击加成立即生效
updated.action = escoffier.cast_skill_tick()
print(calculate_action(updated).damages[0].to_display_json())
```

队伍动作按 `active_index` 自动判断前后台。装备者进行治疗后，装备者及受治疗角色获得持续3秒的「甘美回奏」；全队治疗、自我治疗不会让同一角色重复获得同来源效果。只有受治疗而没有进行治疗的角色，不会触发自己的武器。`hit=False` 不阻止动作本身的治疗及其武器触发。

新效果由 `applied_effects` 返回，显式调用 `apply_effects()` 后影响后续计算，不追溯影响触发它的本次伤害和治疗。同来源、同目标的效果再次触发会刷新。程序不判断满血或治疗溢出，不推进时间；到期后需自行移除效果。常驻和后台被动已自动计算，不要再作为普通 Buff 重复添加。

```python
from gi_simulator import WeaponBuild

saved_json = weapon.model_dump_json()
restored = WeaponBuild.model_validate_json(saved_json)
```

保存内容为武器选择与等级、突破、精炼；恢复后使用当前本地数据计算。展示摘要含额外说明，百分比显示为百分数，不作为配置输入。

运行完整示例：`python -m examples.weapons`。旧数据目录缺少武器资源时，先执行 `python scripts/update_game_data.py --skip-enka`。

## 配置圣遗物：黄金剧团样例

目前支持黄金剧团、深廊终曲和散件。三种构建方式都返回 `ArtifactBuild`，可以传给 `SimulationRequest(artifacts=...)` 或 `PartyMember(artifacts=...)`。独立治疗请求分别使用 `caster_artifacts`、`target_artifacts`。圣遗物配置不会修改角色对象，也不会自动添加武器。

### 1. 直接输入副词条

手工构建默认为五件五星满级圣遗物：花提供4780生命，羽提供311攻击；沙、杯、冠需要显式选择主词条。`substats` 只填写副词条汇总，不包含主词条、角色基础属性或套装效果。

```python
from gi_simulator import artifacts_from_stats, SimulationRequest, calculate_damage, load_character
from gi_simulator.skills import escoffier

main_stats = {
    "sands": "attack_percent",
    "goblet": "cryo_damage_bonus",
    "circlet": "crit_damage",
}
artifacts = artifacts_from_stats(
    main_stats=main_stats,
    substats={"attack_percent": 49.55, "crit_rate": 33.05, "crit_damage": 66.05},
    sets={"goldentroupe": 4},
)
result = calculate_damage(SimulationRequest(
    character=load_character("escoffier"),
    skill=escoffier.skill_tick(),
    artifacts=artifacts,
))
print(result.to_display_json())
```

固定属性直接输入数值，百分比以百分数输入，例如 `"crit_rate": 33.05` 表示增加33.05个百分点。允许的副词条及自动模式每条数值为：

| 字段 | 属性 | 每条数值 |
|---|---|---:|
| `flat_hp` | 固定生命 | 253.94 |
| `flat_attack` | 固定攻击 | 16.535 |
| `flat_defense` | 固定防御 | 19.675 |
| `hp_percent` | 生命百分比 | 4.955% |
| `attack_percent` | 攻击百分比 | 4.955% |
| `defense_percent` | 防御百分比 | 6.195% |
| `crit_rate` | 暴击率 | 3.305% |
| `crit_damage` | 暴击伤害 | 6.605% |
| `elemental_mastery` | 元素精通 | 19.815 |
| `energy_recharge` | 元素充能效率 | 5.505% |

沙可选生命／攻击／防御百分比、精通或充能；杯可选生命／攻击／防御百分比、精通或伤害加成；冠可选生命／攻击／防御百分比、精通、双暴或 `healing_bonus`。伤害杯字段为 `pyro_damage_bonus`、`hydro_damage_bonus`、`anemo_damage_bonus`、`electro_damage_bonus`、`dendro_damage_bonus`、`cryo_damage_bonus`、`geo_damage_bonus`、`physical_damage_bonus`。

### 2. 按有效词条数量生成

```python
from gi_simulator import artifacts_from_rolls

artifacts = artifacts_from_rolls(
    main_stats=main_stats,
    effective_stats=["attack_percent", "crit_rate", "crit_damage"],
    total_rolls=30,
    sets={"黄金剧团": 4},
)
print(artifacts.roll_counts)  # 攻击百分比、暴击率、暴伤各10条
print(artifacts.substats)    # 分别为49.55、33.05、66.05
```

`total_rolls` 只统计副词条。可传 `weights={"crit_damage": 2}`，其他所选属性的权重默认为1；按最大余数法分配整数条数，总数保持不变。余数相同时按上表字段顺序分配，与输入列表顺序无关。

自动模式生成理论汇总属性，不模拟单件强化或主副词条冲突，不补无效词条，不优化伤害，也不因暴击率溢出重新分配。计算伤害期望时，有效暴击率仍限制为100%。

### 3. 从 Enka 展示角色导入

```python
import asyncio
from gi_simulator import fetch_enka_characters, artifacts_from_enka

async def import_player_artifacts(uid, donor_character_id):
    characters = await fetch_enka_characters(uid)
    for character in characters:
        print(character.id, character.name)
    donor = next((c for c in characters if c.id == donor_character_id), None)
    if donor is None:
        raise ValueError("该角色未在展示栏中公开")
    return artifacts_from_enka(donor, sets={"goldentroupe": 4})

# artifacts = asyncio.run(import_player_artifacts(你的UID, 展示角色ID))
# 将 artifacts 传给上面的 SimulationRequest，目标角色仍使用 load_character()。
```

导入保留真实装备的主副词条、等级、星级和部位，不会换算成平均词条。可以借用其他角色的装备；来源角色的武器、突破属性、天赋及总面板均不复制。缺件时只导入现有装备，无装备则报错。

省略 `sets` 时保留原套装；包含当前未支持的套装时会明确报错，即使只穿了一件该套装。可以显式传 `sets={"goldentroupe": 4}` 替换套装效果，或传 `sets={}` 按散件计算。覆盖套装不会改变主副词条，件数不能超过导入装备数，也不会修改玩家展示栏。

只有 `fetch_enka_characters()` 会主动联网，错误会保留原始原因，不需要 Redis。导入需要本地 Enka 物品映射资源；缺失时先运行更新命令。如果要直接使用玩家完整面板，可将 Enka 角色传给计算请求并省略 `artifacts`，避免重复装备。

### 套装效果、队伍与保存

套装标识支持 `"黄金剧团"`、`"goldentroupe"`、`15032`。二／三件套自动提供20%战技增伤，四／五件套自动提供45%战技增伤；一件无套装效果，`sets={}` 为散件。

后台额外25%战技增伤现在根据 `off_field`（单段计算）或队伍的 `active_index` 自动生效。登场后两秒内使用显式装备状态，此时战技增伤合计70%：

```python
from gi_simulator import EquipmentState, GoldenTroupeState

state = EquipmentState(golden_troupe=GoldenTroupeState(recent_switch=True))
# 单段请求：SimulationRequest(..., equipment_state=state)
# 队伍请求：ActionRequest(..., equipment_states={角色ID: state})
# 调用者确认登场两秒窗口结束后：
state.golden_troupe.recent_switch = False
```

不要再手动添加黄金剧团后台额外增伤 Buff，以免与自动效果叠加。`switch_active_member(request, index)` 返回切换后的请求和状态事件，自动开启登场保留窗口；直接修改 `active_index` 只改变前后台，不推断是否刚登场。程序不推进时间，也不自动清除到期效果。装备模块、触发顺序与扩展方法见 [装备效果管理](docs/equipment.md)。

`damage_types` 可选 `normal`、`charged`、`plunge`、`skill`、`burst`；空列表表示不限类型，限定伤害类型的 Buff 不作用于治疗。现有爱可菲技能自带类型分类，始基力保持未分类。自定义技能必须显式指定 `Skill(damage_type="skill", ...)` 才会获得剧团增伤。

```python
from gi_simulator import ArtifactBuild

print(artifacts.to_display_json())  # 主副词条、分配明细、自动规则和手工条件
saved_json = artifacts.model_dump_json()
restored = ArtifactBuild.model_validate_json(saved_json)
```

百分比在 `ArtifactBuild` 中一直保存为百分数，进入计算时才转换。请用 `model_dump_json()` 保存配置；展示摘要含额外说明字段，不作为配置输入。

运行完整示例：

```bash
python -m examples.artifacts
python -m examples.artifacts --uid <UID> --character-id <角色ID>
```

## 施放技能与治疗

爱可菲的技能施放接口支持普攻、重击、下落攻击、点按战技、爆发、战技单次持续攻击、天赋单次持续治疗和六命追加攻击。队伍需包含施放者，最多 4 人，同一角色不能重复。突破天赋按角色的突破阶段启用，命座效果按配置启用。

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

`action_result.applied_effects` 是本次新施加的效果。命中后的减抗和治疗后的武器增益不会计入触发它们的这一击；一命属于施放时生效的增益，已计入本次伤害。后续动作都需显式应用效果，例如再计算一次战技持续攻击：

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

持续治疗使用这次请求中爱可菲的攻击力，治疗 `active_index` 指定的角色。请在效果有效时调用；程序不会验证此前是否施放了爆发。`action_result.periodic_effects` 提供持续时间、间隔和后续动作，持续治疗为 9 秒（四命后 15 秒）、每 1 秒一次，战技持续攻击间隔未提供时为 `None`。程序不自动推进时间或统计整段总伤害、总治疗。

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

水冰减抗只影响水伤和冰伤。目前实现爱可菲一至六命；不计算其他角色的命座效果、烹饪、自动元素附着和自动反应。命座的持续时间和条件触发由调用方显式管理，参见“配置命座”。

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

### Action 生效 buff 日志

`calculate_action(request)` 默认不打印；传入 `print_buffs=True` 时，在结算完成后打印每个伤害段及各治疗目标实际使用的 buff 名称和数值，百分比显示为 `%`。日志包含显式 buff、敌人减益、圣遗物词条/套装及武器攻击力被动，并按伤害类型、元素和治疗用途筛选；已有角色面板及武器基础属性不作为 buff 重复列出。

施放时立即生效的效果会计入本次日志；本次命中或治疗后新触发、尚未应用的效果不会提前列入。持续时间仍由调用者管理，过期效果需要自行移除。

```python
result = calculate_action(request)  # 默认静默计算
result = calculate_action(request, print_buffs=True)  # 开启打印
print('\n'.join(result.buff_log))  # 随时查看本次结算保存的日志
```

### 丝柯克、苍耀与深廊终曲

现支持 `skills.skirk` 的普通/七相一闪攻击、两种爆发、战斗天赋与 C0–C6，支持 `load_weapon('苍耀')` 和 `sets={'深廊终曲': 4}`。角色及装备条件通过 `SkirkState` / `EquipmentState` 显式传递，使用 `apply_action_result` 回填，命座追击通过 `make_followup_request` 单独结算。

```sh
python scripts/update_game_data.py --skip-enka --genshindb-ref 49a6544a6c6ae36089cb42fa591fc46f01de8bcf
python -m examples.skirk --constellation 6 --refinement 1 --print-buffs
```

完整 API、单段追击衔接、触发资格、到期管理和机制来源见 [丝柯克说明](docs/skirk.md)。当前仍为无时钟计算；不会自动推断凋尽触发间隔或模拟资源随时间流失。


### 芙宁娜与队伍生命值

支持芙宁娜 C0～C6、荒芒形态和静水流涌之辉。调用 `initialize_health()` 显式初始化队伍生命值，再用动作接口计算扣血、有效治疗、气氛值及装备触发。持续时间和触发间隔由调用方确认。

运行 `python -m examples.furina`，接口及结算约定见 [芙宁娜文档](docs/furina.md)。

## 角色代码组织

爱可菲、芙宁娜和丝柯克按角色目录组织，角色专属数据与技能逻辑放在一起：

```text
src/gi_simulator/
├── skills/
│   ├── escoffier/
│   │   ├── __init__.py       # 保留 escoffier.cast_* 等调用入口
│   │   ├── actions.py        # 技能与动作定义
│   │   └── constellations.py # 命座逻辑
│   ├── furina/
│   │   ├── __init__.py       # 保留 furina.cast_* 等调用入口
│   │   ├── models.py         # 角色状态和触发条件
│   │   ├── actions.py        # 技能与动作定义
│   │   ├── state.py          # 状态更新和事件处理
│   │   └── constellations.py # 命座逻辑
│   └── skirk/                # 与 furina 相同的组织方式
├── equipment/models.py       # 装备状态和触发条件
└── models/
    ├── health.py             # 通用生命值数据与事件
    └── combat_state.py       # 通用 HitContext 和 StateEvent
```

角色 `models.py` 只依赖基础模型和校验库；包入口按需加载技能实现，避免动作请求引用角色状态时产生循环导入。顶层 `gi_simulator` 的状态类导出保持不变；直接访问内部模块时，使用 `skills.furina.models`、`skills.furina.state` 等新路径。爱可菲目前没有独立状态模型，其角色目录仅包含技能定义和命座逻辑；需要跨动作保存专属状态时再增加 models.py 和 state.py。
