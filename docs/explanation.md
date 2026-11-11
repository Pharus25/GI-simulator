# 机制阅读与运行解释

角色、武器、圣遗物采用同一条阅读路径：先在 [机制索引](mechanisms.md) 找到规则，再看所属目录的 `hooks.py` 确认执行阶段，最后进入 `mechanics.py` 看条件与变化。`buffs.py` 集中放置增益构造函数；数值参数和声明位于 `definition.py`；输入与状态模型位于 `models.py`；上游数据校验位于 `validation.py`。

| 文件 | 要回答的问题 |
| --- | --- |
| `definition.py` | 有哪些技能、参数与机制？ |
| `buffs.py` | 可能获得什么 Buff，各字段如何构造？ |
| `mechanics.py` | 在什么条件下执行，产生什么变化？ |
| `hooks.py` | 哪个阶段调用哪些机制，先后顺序如何？ |
| `models.py` | 哪些状态会保留，哪些资格要显式传入？ |
| `validation.py` | 实现依赖哪些上游参数与描述？ |

`collect_buffs()` 仍返回 `list[Buff]`，并参与真实计算。读取现有增益与触发新机制是两件事：读取芙宁娜当前气氛值产生的增伤，不会重新增加气氛值；命中触发武器增益后，增益才会进入对应的持续效果或状态。

## 查看一次动作

```python
from gi_simulator import TraceCollector, calculate_action, format_trace

explanation = TraceCollector('full')
result = calculate_action(request, explanation=explanation)
print(format_trace(result.trace))
# 需要完整 Buff 字段快照时：format_trace(result.trace, include_details=True)

# 只看某个来源，也可以按 kind 或 mechanism_id 筛选。
for entry in explanation.select(source='character:furina'):
    print(entry.phase, entry.mechanism_id, entry.status, entry.details)
```

可运行的完整示例：`python -m examples.explanation`。

`TraceEntry` 是一条发生在真实执行路径中的记录。它包含递增序号、来源、机制标识、阶段、伤害段索引、状态，以及当时的数值快照。`TraceCollector` 收集这些记录，可跨多次调用共用。每次 `ActionResult.trace` 只包含该次调用的记录，旧结果不会随收集器继续追加而改变。

默认 `triggered` 模式保存实际执行与必要的读取记录；`full` 另外保存已评估规则的未触发原因。没有经过的分支不会为了日志额外求值，也不将未装备的武器、未入队的角色全部列为失败。`status='info'` 表示信息，不能据此判断技能触发。

| 记录 | 含义 |
| --- | --- |
| `buff_collected` / `buff_read` | 收集或读取当前可用增益，不代表新获得 |
| `buff_used` | 增益的列明字段被本次伤害或治疗计算使用 |
| `buff_filtered` | 增益不适用于当前伤害类型；仅完整模式显示 |
| `equipment_trigger` / `character_mechanism` | 具体机制分支实际执行，或完整模式下未满足条件 |
| `effect_applied` | 持续效果进入对应目标的效果列表 |
| `damage_resolved` | 本次伤害已结算 |
| `healing_calculated` | 基础治疗公式已计算 |
| `healing_resolved` / `health_changed` | 动作治疗结果 / 实际生命变化，溢出治疗另有记录 |
| `followup_pending` | 追加动作待调用方执行 |
| `state_carried` | 动作结果已复制到下一份请求 |

查看 `details.used_fields` 可以区分增益中真正参与计算的字段。计算前的属性快照可能多次读取同一 Buff，这些读取不等于多次触发或重复叠加。外部直接传入、未声明来源的 Buff 标为 `external`。持久 `AppliedEffect.origin` 保存来源、规则和持有者，随效果复制及序列化；这个可选字段不参与数值运算，未声明来源时无需填写。

## 查询机制目录

```python
from gi_simulator import list_mechanisms

for rule in list_mechanisms('character:furina'):
    print(rule.name, rule.phase, rule.condition, rule.effect, rule.implementation)

# 也支持 weapon:azurelight、artifact:goldentroupe；省略来源列出全部注册规则。
```

目录来自注册项指向的 `definition.MECHANISMS`。它不执行机制，也不读取当前战斗状态。规则实现与日志应使用同一个稳定标识；新增规则后运行 `python scripts/generate_mechanism_docs.py` 更新索引。

## 连续动作与显式资格

```python
from gi_simulator import apply_action_result

next_request = apply_action_result(request, result, explanation=explanation)
# 为 next_request 设置下一动作，再调用 calculate_action。
```

收集器记录调用顺序，`phase` 表示引擎阶段，均不代表游戏时间。持续时间、冷却是否就绪、周期效果与追加动作仍由调用方显式控制。日志不会推进时间、抽样触发概率或自动执行待处理动作。`calculate_healing(..., trace=字典)` 收集治疗数值计算明细，供 Buff 字段使用情况分析；机制触发日志通过 `explanation=TraceCollector()` 收集。
