"""乘浪的回旋：在场施放元素战技后按队内水元素角色数提升生命值上限。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_KEY,
    BUFF_SECONDS,
    COOLDOWN_SECONDS,
    ICD_KEY,
    KEY,
    PASSIVE_NAME,
    SOURCE,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active or state.hp_percent <= 0:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            hp_percent=state.hp_percent,
        ),
        SOURCE, 'whirl', owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'whirl', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'whirl', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()

    _, _, _, (base_hp, per_hydro_hp, max_hydro_hp) = resolve_weapon_properties(context.weapon)
    hydro_count = sum(1 for member in request.party if member.character.element == Element.HYDRO)
    hp_percent = base_hp + min(max_hydro_hp, per_hydro_hp * hydro_count)
    new_state = state.model_copy(update={'active': True, 'hp_percent': hp_percent, 'icd_ready': False})
    explain(
        SOURCE, 'whirl', owner_id=identity,
        hydro_count=hydro_count, hp_percent=hp_percent,
        duration=BUFF_SECONDS, cooldown=COOLDOWN_SECONDS,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=COOLDOWN_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
        state.hp_percent = 0.0
    elif key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Waveriding Whirl window: {key}')


def expire_waveriding_whirl(request, source_id, window='buff', *, explanation=None):
    """显式接口：``window`` 为 'buff' 或 'icd'；返回新请求。"""
    key = {'buff': BUFF_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Waveriding Whirl', explanation=explanation, window=window,
    )


class WaveridingWhirl(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)
