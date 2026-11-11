# 角色与装备扩展

扩展通过 `register_character()`、`register_equipment()` 显式注册。
角色和装备的持续状态、动作输入、逐段输入及报告均根据注册项选择具体模型。
注册后无需修改请求的联合类型，也无需调用 `model_rebuild()`。

## 角色数据与机制注册

`load_character("kaeya")` 加载角色基础数据，`get_character_identity("kaeya")` 查询英文键和 ID；这两项都不要求实现或注册凯亚的技能。角色目录位于 `catalog/characters.py`，普通角色身份按需读取本地元数据，内置机制角色的身份在此集中声明，导入时不读取资源。

`CharacterRegistration` 只登记已经实现的战斗机制，包括技能模块、钩子和状态/输入/报告模型。只有基础数据的队友无需注册。`resolve_character_id()` 还支持已注册扩展的自定义英文键。

## 新增角色机制

在角色模块中定义 `CharacterDefinition`、技能构造函数和 `build_effects(request)`。
需要持久状态、动作输入或报告时，分别定义继承 `StrictModel` 的模型；无须声明空模型。
内置角色在 `extensions/builtins.py` 中注册。应用自行提供的扩展需在构造请求前调用注册函数。

```python
from gi_simulator import CharacterIdentity, CharacterRegistration, register_character

# 放在扩展自己的 identity.py 中，供技能定义和注册项共同导入。
CHARACTER = CharacterIdentity("my_character", 12345678)  # 真实角色 ID

register_character(CharacterRegistration.for_character(
    CHARACTER,
    action_loader="my_package.mechanics:build_effects",
    definition_loader="my_package.definition:DEFINITION",
    hooks_loader="my_package.hooks:combat_hooks",
    state_model="my_package.models:MyState",
    input_model="my_package.models:MyInputs",
    hit_input_model="my_package.models:MyHitInputs",
    report_model="my_package.models:MyReport",
    validate_data="my_package.validation:validate_data",
))
```

技能模块同样引用这份身份，用定义构造动作和伤害来源：

```python
from my_package.identity import CHARACTER
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

DEFINITION = CharacterDefinition.for_character(CHARACTER, {
    "skill_hit": DamageComponent("combat2", "param1", "cryo", damage_type="skill"),
}, extra_parameters={
    "heal_percent": ("combat2", "param2"),
    "heal_flat": ("combat2", "param3"),
})

def cast_skill(level=10):
    return DEFINITION.action("skill", level=level)
```

示例中的参数位置需要按该角色的上游技能标签核对。`extra_parameters` 声明治疗、资源等额外系数的位置；实际结算可用 `DEFINITION.named_parameter("heal_percent", level)` 读取，`load_skill_parameters()` 也会从同一份声明导出该参数，通用数据读取器无需增加角色名判断。伤害组件已声明的倍率会自动导出，固定倍率组件不从上游导出。

参数导出直接使用 `components` 和 `extra_parameters` 中的语义名称；多段伤害分别导出，例如 `normal_attack_3_hit_1`、`normal_attack_3_hit_2`。

动作 key 的合法性与效果结算仍由角色模块负责；定义统一生成动作的角色 key/ID。内置角色状态通过 `OwnedCharacterState` 校验其共享身份，仍拒绝其他角色作为来源。

字符串引用使用 `模块:属性` 格式，模块和回调延迟加载。也可以直接传模型类及加载回调。
`action_loader` 指向接收 `ActionRequest` 并返回 `ActionEffects` 的结算函数；`definition_loader` 返回 `CharacterDefinition`，复用倍率、来源和等级解析。
`validate_data` 接收下载后的资源目录，仅在数据校验时调用。
`energy_max` 可选，用于验证角色能量上限；特殊资源约束放在角色的 `validate_request` 中。

钩子使用类型明确的 `CharacterHooks`：

```python
from gi_simulator import CharacterHooks

def combat_hooks():
    return CharacterHooks(
        initialize=initialize,
        before_hit=before_hit,
        on_party_damage=on_party_damage,
        order={"before_hit": 50, "on_party_damage": 50},
    )
```

只提供需要的回调。`initialize` 可以通过 `setdefault` 初始化默认角色状态。
普通角色钩子接收引擎拥有的请求副本和结果累加器；可更新角色状态、报告与效果。
完整阶段与参数见 [事件说明](events.md)。

## 新增装备

声明 `EquipmentRegistration(kind="weapon"或"artifact", ...)`。
实现继承 `EquipmentEffect` 的效果类，仅覆盖需要的钩子；默认钩子返回空结果。

- 武器注册提供 `WeaponMetadata`，包含名称、类型、主属性和稀有度。
  副属性支持攻击、防御、生命百分比、精通、充能、双暴及物理增伤；精通摘要保持固定数值。
- `passive_validator(entry, rank)` 验证每个精炼档位并返回参数列表。
- `summary_builder(ranks)` 返回该精炼档位的被动摘要字段。
- 圣遗物注册提供 `min_pieces`、`artifact_rules_loader`，可用 `passive_validator(data)` 验证描述。
- `effect_loader` 可以是效果类或 `模块:类名`，每次分发构造独立无状态处理器。
- `state_model`、`input_model`、`hit_input_model` 均可省略。

装备键统一使用注册键：`weapon:azurelight`、`artifact:goldentroupe` 等。
在效果钩子中，`context.state.effect(装备键)` 读取或初始化上下文副本的默认状态槽。
通过 `EquipmentEffects.state_changes` 返回 `StateChange(持有者ID, 装备键, 新状态)`；
消费触发资格时通过 `input_changes` 返回 `InputChange(持有者ID, 装备键, 新输入)`。
状态、资格和 Buff 由引擎统一应用，处理器不得直接修改请求。

## 输入、状态与报告

```python
from gi_simulator import (
    EquipmentState, GoldenTroupeState, FurinaTriggers, HitContext, SkirkHitInputs,
    get_character_state,
)

# 动作输入：每次应用动作结果后清空。
request.character_inputs = {"furina": FurinaTriggers(c4_ready=True)}

# 逐段输入：角色 ID 必须属于队伍。
context = HitContext(character_inputs={
    "skirk": SkirkHitInputs(wither_ready=True, c6_ready=False),
})

# 装备持有者、注册键必须与实际配装相符。
state = EquipmentState(effects={
    "artifact:goldentroupe": GoldenTroupeState(recent_switch=True),
})

# 读取已有状态；返回原对象，可以修改后用于下一次计算。
get_character_state(request, "skirk").subtlety = 45
```

| 容器 | 内容 |
| --- | --- |
| `character_states[角色ID]` | 持续角色状态 |
| `character_inputs[角色ID]` | 本次动作的角色资格和输入 |
| `equipment_states[持有者ID].effects[装备键]` | 持续装备状态 |
| `equipment_inputs[持有者ID][装备键]` | 本次动作的装备输入 |
| `HitContext.character_inputs[角色ID]` | 当前伤害段的角色输入 |
| `HitContext.equipment_inputs[持有者ID][装备键]` | 当前伤害段的装备输入 |
| `character_reports[角色ID]` | 本次计算报告，不作为持续状态传递 |

输入容器的持有者可以填写英文键或数字 ID，英文键忽略大小写和首尾空格；验证后内部统一使用整数 ID。名称与 ID 指向同一角色时会报重复来源错误。读取现有状态使用 `get_character_state()`、`get_equipment_state()`、`get_health_state()`；读取动作报告使用 `get_character_report()`。普通字典下标仍使用整数 ID。扩展注册中的 `character_id` 保留真实数字 ID，注册完成后可通过注册英文键调用公开接口。

未知注册标识、错误模型、队伍外来源和未装备物品的输入会报错。
容器完整保留具体模型的字段；可使用导出的 `CharacterStates`、`CharacterInputs`、
`CharacterHitInputs`、`CharacterReports`、`EquipmentInputs`、`EquipmentHitInputs` 配合
`pydantic.TypeAdapter` 做校验与 JSON 往返。持续状态通过 `apply_action_result()` 独立复制。
手工嵌套修改也会在计算入口重新校验。

## 队伍通知

`on_party_damage`、`on_party_healing` 面向全队已注册角色及已装备的武器和圣遗物，
包括后台持有者。原有施法者装备命中、治疗钩子继续处理自身机制。
实现同一个触发时只选择一条路径，避免重复触发。

每个观察者收到独立的事件快照；通知描述已完成的计算，不能回写原结果。
生命变化通知在整批目标结算后执行，先角色、后全队武器和圣遗物。
装备观察者可通过 `hook_order` 设置阶段优先级，角色通过 `CharacterHooks.order` 设置。
伤害、治疗通知不接受外部注入，不推进时间，不执行追加动作。

## 机制声明与追踪

新增实现按 `definition.py`、`buffs.py`、`mechanics.py`、`hooks.py`、`models.py`、`validation.py` 分工。
纯 Buff 工厂放在 `buffs.py`；业务条件及变化放在具名机制函数；`hooks.py` 负责阶段顺序。
角色动作统一从 `skills.<角色>.actions` 导入，状态和触发输入从 `models` 导入，独立机制从 `mechanics` 导入，数据检查从 `validation` 导入。武器、圣遗物也使用各自目录中的对应模块。

```python
from gi_simulator.skills.furina import actions as furina
from gi_simulator.skills.furina.models import FurinaState
from gi_simulator.skills.furina.mechanics import expire_furina
from gi_simulator.equipment.weapons.azurelight.models import AzurelightState
from gi_simulator.equipment.weapons.azurelight.hooks import Azurelight
```

角色与装备注册项均支持可选 `mechanisms_loader="my_package.definition:MECHANISMS"`。
每条声明提供 `id`、`name`、`phase`、`condition`、`effect`、`implementation`。
标识以注册来源为前缀，例如 `character:my_character.hp_conversion`；实现使用 `模块:函数`。
`list_mechanisms()` 汇总这些声明；未提供机制声明的扩展不出现在目录中。
圣遗物使用 `artifact_rules_loader="my_package.definition:ARTIFACT_RULES"` 延迟加载属性规则。

追踪工具位于 `models.trace`。实际分支执行后调用 `emit_trace`，未满足相关条件时用
`status="skipped"` 记录第一个失败原因。属性读取用 `status="info"`，不得仅因钩子被调用便记作触发。
`register_buff_source(buff, source, mechanism_id, owner_id=...)` 关联实际 Buff 对象，
无需改变 `collect_buffs()` 的返回类型；持久效果通过 `AppliedEffect.origin` 延续来源。

可参考角色 `skills/furina/`、武器 `equipment/weapons/azurelight/`、圣遗物
`equipment/artifacts/scroll/` 的完整分工。修改声明后运行
`python scripts/generate_mechanism_docs.py`，并用 `--check` 验证文档同步。
