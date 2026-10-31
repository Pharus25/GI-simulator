# 爱可菲使用指南

通用安装、配装、切人和状态传递见 [README](../README.md)。本页说明角色技能、命座和实机对比示例。

## 技能与动作

```python
from gi_simulator import ActionRequest, PartyMember, load_character, calculate_action, apply_action_result, get_character_report
from gi_simulator.skills import escoffier

request = ActionRequest(
    action=escoffier.cast_burst(level=10),
    party=[PartyMember(character=load_character("escoffier"), constellation=6),
           PartyMember(character=load_character("barbara"))],
)
result = calculate_action(request)
request = apply_action_result(request, result)
request.action = escoffier.recovery_tick()
healing_result = calculate_action(request)
```

| 用途 | 单段接口 | 动作接口 |
| --- | --- | --- |
| 普攻 | `normal_attack_1()`、`normal_attack_2()`、`normal_attack_3_hit_1()`、`normal_attack_3_hit_2()` | `cast_normal_attack_1()`～`cast_normal_attack_3()` |
| 重击/下落 | `charged_attack()`、`plunge_collision()`、`low_plunge()`、`high_plunge()` | 同名接口加 `cast_` 前缀 |
| 战技初始/持续攻击 | `skill_initial()`、`skill_tick()` | `cast_skill()`、`cast_skill_tick()` |
| 爆发 | `burst()` | `cast_burst()` |
| 持续治疗 | — | `recovery_tick()` |
| 六命追加 | `c6_followup()` | `cast_c6_followup()` |

普攻第三段的动作包含两次命中；下坠碰撞和落地冲击需分别调用。普通攻击、重击和下落不会触发水冰减抗。

爆发计算一次冰伤与全队治疗。突破一产生持续治疗描述；突破四后战技/爆发相关命中根据队伍水冰人数产生减抗，影响后续攻击。`hit=False` 不取消爆发治疗。持续治疗使用当前攻击力，目标是 `active_index`；调用方确认其窗口有效。

`level` 默认是基础天赋等级，三命提高战技三级、五命提高爆发三级，上限十五级。已计入命座的等级使用 `level_mode="final"`，如 `cast_burst(level=13, level_mode="final")`。康复食疗与六命固定倍率不随天赋等级提升。

## 命座触发与次数传递

一命在四人全水冰且爱可菲突破四后，施放战技或爆发时为全队产生十五秒的冰元素暴击伤害加成；对本次施放生效，未命中也会产生。同来源只刷新，不叠加。后续动作使用 `apply_action_result` 同时传递增益和命座状态。

二、四、六命通过 `EscoffierState`（存放于 `character_states[10000112]`） 显式管理。调用方确认持续时间；上下文没有计时器，剩余次数为零表示该效果不可触发。战技和爆发返回初始化后的角色状态，以及 `activated_durations` 中本次新激活效果的持续秒数：

```python
from gi_simulator import ActionRequest, PartyMember, load_character, calculate_action, apply_action_result
from gi_simulator.skills import escoffier

member = PartyMember(character=load_character("escoffier"), constellation=6)

request = ActionRequest(party=[member], action=escoffier.cast_skill())
result = calculate_action(request)
request = apply_action_result(request, result)
print(get_character_report(result, "escoffier").activated_durations)  # 六命时 {'c2': 15, 'c6': 20}
```

每次计算返回独立结果，不修改输入。计算后使用 `apply_action_result(request, result)` 传递 `result.character_states`；重复计算同一请求不会自动消耗输入中的次数。状态的 `source_id` 为爱可菲角色 ID，来源必须在队伍中，且配置的命座与突破必须满足对应条件。

| 效果 | 输入与返回规则 |
| --- | --- |
| 二命 | 战技重置 `c2_stacks=5`，有效十五秒。其他前台角色的普通攻击、重击、下落、战技、爆发冰伤消耗一层；使用爱可菲当前攻击力的 240%，添加到伤害基础值，结果见 `breakdown.additive_base_damage`。 |
| 四命 | 爆发重置 `c4_remaining=7`，康复食疗持续十五秒。`c4_mode='none'` 算普通治疗；`'triggered'` 算双倍治疗并消耗一次、实际回能两点；默认 `'expected'` 算单次期望治疗和回能，不消耗实际次数。 |
| 六命 | 战技重置 `c6_remaining=6`。调用 `escoffier.cast_c6_followup()` 前，设 `c6_ready=True`，确认机关仍有效、前台普攻/重击/下落已命中且零点五秒冷却已结束；计算一次 500% 攻击力冰元素战技伤害。 |

结果的 `c2_consumed`、`c4_consumed`、`c6_consumed` 为本次实际消耗；`energy_restored` 为实际回能，`expected_energy` 为期望回能。四命期望概率按当前暴击率限制到 0～100%，每次只计算给定剩余次数下的一次治疗，不能用期望结果代替随机过程的实际次数消耗。次数耗尽时计算普通治疗，强制成功触发会报错。

回能同时统一报告在 `ActionResult.energy_events`：实际回能为 `direct_energy`，期望值为 `expected_energy`。
上述两个旧字段是同一次结果的兼容摘要，不应与事件再次累计；当前能量不会自动增加。详见[事件说明](events.md)。

六命追加攻击发射后就消耗一次，即使该次追加攻击 `hit=False`；此时不产生伤害或命中减抗。输出会清除 `c6_ready`，下一次需重新确认。六命不会重置二命层数或再次触发一命。

二命按单目标、单次命中消耗；多段或多目标请逐次计算并传递剩余层数。没有专属动作模块的队友，可把手工 `Skill` 直接传给 `ActionRequest.action`，伤害归属于 `caster_index` 指定的角色；冰伤需设置正确的 `damage_type`。

效果到期时，由调用方移除对应的 `AppliedEffect`，并将上下文的 `c2_stacks`、`c4_remaining` 或 `c6_remaining` 清零；六命同时清除 `c6_ready`。角色切换后用 `active_index` 表示当前前台。独立伤害中需要手工传入已生效的 Buff；`additive_base_damage` 表示进入增伤等乘区之前的固定基础附加伤害，不是攻击力加成。

完整示例涵盖六命配置、二命队友伤害、四命期望/实际治疗和六命追加攻击：

```bash
python -m examples.constellations
```

## 实机对比样例

```bash
python -m examples.escoffier
python -m examples.escoffier --cryo-aura
```

样例固定使用100级六命爱可菲、90级精5香韵奏者、黄金剧团4件套、攻击沙/冰伤杯/爆伤头，天赋基础10/10/10，计入命座后10/13/13。圣遗物主副词条合计为生命4780、攻击1197、防御16、暴击率58.3%、暴击伤害135.2%、充能27.9%、冰伤46.6%。攻击1197是已折算的圣遗物总贡献，样例按固定基础攻击等效还原，不重复叠加主词条；这不是对真实副词条分布的反推。

默认敌人110级、物理/冰基础抗性均为10%，可用 `--enemy-level` 和 `--resistance` 修改。队伍选用爱可菲、凯亚、重云、芭芭拉，队友不施放技能、普攻无附魔、无反应。`--cryo-aura` 显式启用敌人冰附着/冻结时的冰共鸣条件暴击率，不影响面板暴击率或四命治疗概率。

输出普通攻击每次命中、前后台战技持续伤害及六命追加伤害、爆发伤害、初始治疗及单次持续治疗；伤害分别列出未暴击、暴击和期望值。分别比较甘美回奏未生效/生效、剧团前台超过2秒/登场2秒内/后台，另列首次未减抗爆发。其余冰伤默认已获得一命加成及55%水冰减抗。各行是独立条件对照，不是一段连续战斗；游戏跳字应对照未暴击或暴击列，输入面板的显示精度可能带来小幅误差。


## 武器与圣遗物条件

香韵奏者的后台攻击加成自动生效；治疗后产生的甘美回奏在应用动作结果后用于后续计算。黄金剧团四件前台超过两秒为 45% 战技增伤，后台或登场两秒内为 70%，六命追加也属于战技伤害。不要手动重复添加已自动处理的装备 Buff。

运行 `python -m examples.skill_action`、`python -m examples.constellations` 或 `python -m examples.weapons` 查看完整示例。
