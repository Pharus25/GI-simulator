"""群王局戏：在场施放战技获得 6 秒「棋中法度」，重击命中可延长 6 秒。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_KEY,
    BUFF_NAME,
    BUFF_SECONDS,
    EXTEND_SECONDS,
    EXT_KEY,
    EXT_SECONDS,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    SOURCE,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.buff_active:
        return []
    meta, _, _, (atk_percent, em_bonus) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{BUFF_NAME}',
            attack_percent=atk_percent,
            elemental_mastery=em_bonus,
        ),
        SOURCE, 'buff', owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    if context.off_field or cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'buff', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'buff_active': True, 'ext_active': True, 'icd_ready': False})
    explain(SOURCE, 'buff', owner_id=identity, duration=BUFF_SECONDS, cooldown=ICD_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS),
            StateEvent(source_id=identity, key=EXT_KEY, operation='refresh', duration=EXT_SECONDS),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
        ],
    )


def on_charged_hit(context, request, skill, result, hit_context):
    if not hit_context.hit or context.off_field or skill.damage_type != 'charged':
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.buff_active or not state.ext_active:
        return EquipmentEffects()
    new_state = state.model_copy(update={'ext_active': False})
    explain(SOURCE, 'extend', owner_id=identity, extend_duration=EXTEND_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=EXT_KEY, operation='clear'),
            StateEvent(source_id=identity, key=BUFF_KEY, operation='extend', duration=EXTEND_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.buff_active = False
    elif key == EXT_KEY:
        state.ext_active = False
    elif key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Clash of Kings window: {key}')


def expire_clash_of_kings(request, source_id, window='buff', *, explanation=None):
    """显式接口：``window`` 为 'buff'、'extension' 或 'icd'；返回新请求。"""
    key = {'buff': BUFF_KEY, 'extension': EXT_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Clash of Kings', explanation=explanation, window=window,
    )


class ClashOfKings(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_charged_hit(context, request, skill, result, hit_context)
