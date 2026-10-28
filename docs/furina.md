# 芙宁娜与生命值模拟

支持 C0～C6、荒芒形态、三位沙龙成员、歌者、战斗固有天赋和静水流涌之辉 R1～R5。倍率来自项目 manifest 固定版本；技能/命座描述有指纹校验。

## 调用方式

先构造 `ActionRequest`，再调用 `initialize_health(request, ratios={角色ID: 比例})`，未指定的队员满血。返回独立请求；当前生命值保存在 `health_states`。`calculate_action()` 返回结果后，通过 `apply_action_result()` 携带全部状态到下一动作。

`furina.cast_skill()`、`cast_burst()`、`cast_usher()`、`cast_chevalmarin()`、`cast_crabaletta()`、`cast_singer_tick()`、`cast_passive_tick()`、`cast_c6_healing_tick()` 是显式动作；普通攻击、重击、下落和始基力也有 `cast_*` 接口。直接单段 `calculate_damage()` 只计算所提供的倍率与 Buff；角色事件应走 `calculate_action()`。

重击按切换前形态结算攻击后切换荒芒，已有召唤物共用原持续窗口，不重置持续时间。切换后调用对应阵容的 tick。始基力攻击由调用者通过 `cast_arkhe()` 单独执行，不自动插入普攻。

## 时间与触发

不内置时钟。`FurinaTriggers(arkhe_ready=..., c4_ready=..., c6_ready=...)` 显式确认始基力间隔、四命 5 秒间隔、六命 0.1 秒间隔。四命需要 `EquipmentState(energy=...)`，回能上限为 60。六命的六次触发只在合格攻击实际命中时消耗。

专武通过 `splendor_triggers[持有者ID] = SplendorTriggers(self_ready=..., teammate_ready=...)` 确认两类 0.2 秒间隔；同一动作内每类最多消费一次确认。没有实际血量变化不叠层。`apply_action_result()` 清空这些逐动作资格。

持续攻击与治疗通过 `PeriodicEffect` 描述；上游没有提供基础间隔时 `interval=None`，不猜测召唤物攻速。歌者的固有天赋间隔缩减使用 `interval_multiplier` 描述；生命值变化后，调用方应重新计算其当前间隔。六命持续治疗的 `duration` 表示累计延长的窗口；调用方负责经过时间和剩余窗口。

到期调用 `expire_furina(request, window)`，window 为 `burst`、`salon`、`c6`、`c6_healing` 或 `passive_healing`。`c6` 到期不清除已经触发的持续治疗。专武到期调用 `expire_splendor(request, source_id, 'skill'或'hp')`。

## 生命值结算约定

伤害先使用当前状态计算，随后进行该次命中的扣血与触发；沙龙成员以攻击前严格高于 50% 的队员数量强化伤害。全队治疗使用同一批次开始时的状态计算，然后统一产生生命值事件。新增气氛值不会追溯增强本次治疗。

`HealingResult.amount` 仍是理论治疗量；`health_events` 另外记录有效量、溢出量、来源和变化前后血量。气氛值只统计实际变化；非芙宁娜来源的前台溢出治疗触发独舞，独舞按每位目标自身生命值上限计算。

生命值上限变化按保持当前生命比例同步，不作为额外扣血/治疗事件，不再次触发气氛值或专武。这是本模拟器明确采用的建模约定。单次结算不模拟死亡、复活、怪物行动、附着与反应 ICD。

外部受伤或治疗可通过 `apply_health_changes(request, [HealthChange(...)])` 注入，返回 `(新请求, 生命值事件, 附加效果)`。调用者需保存返回的周期效果；重复目标按输入顺序结算，不同目标的单次批次变化与队员排列无关。

## 示例和验证

运行 `python -m examples.furina` 查看爆发、沙龙扣血、爱可菲全队治疗及后续伤害。运行 `python -m pytest tests/test_furina.py` 验证角色及生命值联动。
