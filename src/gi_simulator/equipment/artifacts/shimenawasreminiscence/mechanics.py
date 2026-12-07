"""追忆之注连：施放元素战技时流失能量，开启普攻 / 重击 / 下落增伤窗口；二件套由 ARTIFACT_RULES 收集。

gcsim 在 ``OnSkill`` 时检查装备者在场、能量 ≥ 15、10 秒冷却未激活，随后 10 帧扣除 15 点能量并加入 10 秒的
AttackMod。冷却与窗口同为 10 秒，本项目合并为一个窗口状态；扣除能量在施放时结算（相差 10 帧，只在这 10 帧内恰好
拾取元素微粒且能量溢出时才会不同）。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import EnergyEvent, StateEvent
from ...common import cast_kind, current_energy
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .definition import SOURCE, DAMAGE_BONUS, DAMAGE_TYPES, ENERGY_COST, WINDOW_DURATION, WINDOW_KEY

NAME = '追忆之注连'


def collect_buffs(context):
    if not context.state.effect(SOURCE).active:
        observe(SOURCE, 'damage_bonus', owner_id=context.character.id, reason='inactive')
        return []
    return [collected(Buff(name=NAME, damage_bonus=DAMAGE_BONUS, damage_types=list(DAMAGE_TYPES)),
                      SOURCE, 'damage_bonus', owner_id=context.character.id)]


def open_window(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    reason = None
    if context.off_field:
        reason = 'off_field'
    elif context.state.effect(SOURCE).active:
        reason = 'window_active'
    elif current_energy(context.character, context.state) < ENERGY_COST:
        reason = 'energy_below_cost'
    if reason:
        explain(SOURCE, 'window', owner_id=identity, triggered=False, reason=reason)
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, energy=-ENERGY_COST, duration=WINDOW_DURATION)
    state = context.state.effect(SOURCE).model_copy(update={'active': True})
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='activate', duration=WINDOW_DURATION)],
        energy_events=[EnergyEvent(kind='energy_drain', source_id=identity, target_id=identity, amount=ENERGY_COST,
                                   reason=NAME)])


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f"Unknown Shimenawa's Reminiscence window: {key}")
    state.active = False


class ShimenawasReminiscence(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)
