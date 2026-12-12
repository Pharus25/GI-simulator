"""夜魂值事件的共用写法：产生 / 消耗夜魂值时发出 ``NightsoulGenerateEvent`` / ``NightsoulConsumeEvent``。

对应 gcsim 夜魂模板的 ``GeneratePoints`` / ``ConsumePoints``：两者每次调用都发出事件（实际变化量可以为 0），
``EnterBlessing`` 与 ``ClearPoints`` 不发。监听者：玛薇卡（消耗→战意）、黑曜秘典（消耗→暴击）、伊安珊突破一（在场角色产生或消耗）。
"""
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import NightsoulConsumeEvent, NightsoulGenerateEvent


def generated(effects, source_id, amount):
    """在 ``effects`` 里记一次产生夜魂值（``amount`` 为实际增加量）。"""
    effects.emitted_events.append(NightsoulGenerateEvent(source_id=source_id, amount=max(0., amount)))


def consumed(effects, source_id, amount):
    """在 ``effects`` 里记一次消耗夜魂值（``amount`` 为实际消耗量）。"""
    effects.emitted_events.append(NightsoulConsumeEvent(source_id=source_id, amount=max(0., amount)))


def emit_generated(ctx, amount):
    """按帧适配器里（没有当前动作的 effects 时）立即发出产生事件。"""
    effects = ActionEffects()
    generated(effects, ctx.owner, amount)
    ctx.run_effects(effects, '夜魂值产生')


def emit_consumed(ctx, amount):
    """按帧适配器里立即发出消耗事件。"""
    effects = ActionEffects()
    consumed(effects, ctx.owner, amount)
    ctx.run_effects(effects, '夜魂值消耗')
