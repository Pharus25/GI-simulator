"""公义的酬报：装备者受到治疗时恢复能量（10 秒限频，后台也可触发，不检查治疗量）。"""
from gi_simulator.models.events import EnergyEvent, HealingResolvedEvent, StateEvent
from ...explanation import explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ICD_KEY, ICD_SECONDS, KEY, PASSIVE_NAME, SOURCE


def on_healed(context, request, event):
    """响应队伍治疗结算事件；装备者作为受治疗目标时恢复能量。"""
    if not isinstance(event, HealingResolvedEvent):
        return EquipmentEffects()
    identity = context.character.id
    # gcsim 的 Heal 在满血溢出与治疗量为 0 时仍发出 OnHeal，且 rightfulreward 不检查 amount <= 0。
    if event.health_events is not None:
        healed = any(e.reason == 'healing' and e.target_id == identity for e in event.health_events)
    else:
        healed = any(h.target_id == identity for h in event.healings)
    if not healed:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'energy', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    meta, _, _, (energy_restore,) = resolve_weapon_properties(context.weapon)
    new_state = state.model_copy(update={'ready': False})
    explain(SOURCE, 'energy', owner_id=identity, energy=energy_restore)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS)],
        energy_events=[
            EnergyEvent(
                kind='direct_energy',
                source_id=identity,
                target_id=identity,
                amount=energy_restore,
                reason=f'{meta["name"]}·{PASSIVE_NAME}',
            )
        ],
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Rightful Reward window: {key}')
    state.ready = True


def expire_rightful_reward(request, source_id, *, explanation=None):
    """显式接口：10 秒限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ICD_KEY),
        label='Rightful Reward', explanation=explanation, window='icd',
    )


class RightfulReward(EquipmentEffect):
    def on_party_healing(self, context, request, event):
        return on_healed(context, request, event)
