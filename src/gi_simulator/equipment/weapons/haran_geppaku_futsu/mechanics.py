"""波乱月白经津：所有元素伤害加成，队友战技积累波穗、自身战技转为波乱；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (SOURCE, KEY, WAVESPIKE_NAME, RIPPING_NAME, MAX_WAVESPIKE, WAVESPIKE_INTERVAL,
                         RIPPING_DURATION, ICD_KEY, RIPPING_KEY)


def collect_passive_buffs(context):
    meta, _, _, (elemental, per_stack) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=meta['name'], all_elemental_damage_bonus=elemental), SOURCE, 'elemental',
                       owner_id=identity)]
    ripping = context.state.effect(SOURCE).ripping
    if ripping:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{RIPPING_NAME}×{ripping}', damage_bonus=per_stack * ripping,
                                    damage_types=['normal']), SOURCE, 'ripping', owner_id=identity))
    return buffs


def observe_cast(context, request):
    """任意队员施放元素战技：装备者不在场时积累波穗；装备者在场施放时把波穗转为波乱（gcsim OnSkill）。"""
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if context.off_field:
        if not state.ready:
            explain(SOURCE, 'wavespike', owner_id=identity, triggered=False, reason='interval')
            return EquipmentEffects()
        new = state.model_copy(update={'wavespike': min(MAX_WAVESPIKE, state.wavespike + 1), 'ready': False})
        explain(SOURCE, 'wavespike', owner_id=identity, caster=request.party[request.caster_index].character.id,
                stacks=new.wavespike)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new)],
            state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh',
                                     duration=WAVESPIKE_INTERVAL)])
    if request.party[request.caster_index].character.id != identity:
        return EquipmentEffects()
    if not state.wavespike:
        explain(SOURCE, 'ripping', owner_id=identity, triggered=False, reason=f'no_{WAVESPIKE_NAME}')
        return EquipmentEffects()
    new = state.model_copy(update={'wavespike': 0, 'ripping': state.wavespike})
    explain(SOURCE, 'ripping', owner_id=identity, stacks=new.ripping, duration=RIPPING_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=RIPPING_KEY, operation='refresh', duration=RIPPING_DURATION)])


def expire_in_place(state, key):
    if key == RIPPING_KEY:
        state.ripping = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Haran Geppaku Futsu window: {key}')


def expire_haran(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'ripping'（波乱结束）或 'icd'（波穗间隔结束）；返回新请求。"""
    key = {'ripping': RIPPING_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Haran Geppaku Futsu', explanation=explanation, window=window)


class HaranGeppakuFutsu(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_party_cast(self, context, request):
        return observe_cast(context, request)
