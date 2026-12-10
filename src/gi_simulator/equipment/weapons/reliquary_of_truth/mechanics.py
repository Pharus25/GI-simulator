"""真语秘匣：常驻暴击率、伪言之秘（在场战技）与真识之月（直接月绽放）。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BOTH_MULTIPLIER,
    KEY,
    MOON_DURATION,
    MOON_KEY,
    MOON_NAME,
    SECRET_DURATION,
    SECRET_KEY,
    SECRET_NAME,
    SOURCE,
)


def collect_passive_buffs(context):
    meta, _, _, (crit_rate, em_bonus, cd_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    state = context.state.effect(SOURCE)
    factor = BOTH_MULTIPLIER if (state.secret_active and state.moon_active) else 1.0

    buffs = [
        collected(
            Buff(name=meta['name'], crit_rate=crit_rate),
            SOURCE,
            'crit_rate',
            owner_id=identity,
        )
    ]
    if state.secret_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{SECRET_NAME}', elemental_mastery=em_bonus * factor),
            SOURCE,
            'secret',
            owner_id=identity,
        ))
    if state.moon_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{MOON_NAME}', crit_damage=cd_bonus * factor),
            SOURCE,
            'moon',
            owner_id=identity,
        ))
    return buffs


def trigger_secret_on_skill(context, request):
    if cast_kind(request) != 'skill':
        return EquipmentEffects()
    identity = context.character.id
    if request.party[request.active_index].character.id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    state_changes = []
    if not state.secret_active:
        state_changes.append(StateChange(identity, SOURCE, state.model_copy(update={'secret_active': True})))
    explain(SOURCE, 'triggers', owner_id=identity, effect='secret', duration=SECRET_DURATION)
    return EquipmentEffects(
        state_changes=state_changes,
        state_events=[StateEvent(
            source_id=identity, key=SECRET_KEY, operation='refresh', duration=SECRET_DURATION
        )],
    )


def trigger_moon_on_direct_lunar_bloom(context, request, event):
    result = event.result
    identity = context.character.id
    if (
        result.breakdown.reaction != Reaction.LUNAR_BLOOM
        or result.breakdown.origin != 'direct'
        or event.source_id != identity
    ):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    state_changes = []
    if not state.moon_active:
        state_changes.append(StateChange(identity, SOURCE, state.model_copy(update={'moon_active': True})))
    explain(SOURCE, 'triggers', owner_id=identity, effect='moon', duration=MOON_DURATION)
    return EquipmentEffects(
        state_changes=state_changes,
        state_events=[StateEvent(
            source_id=identity, key=MOON_KEY, operation='refresh', duration=MOON_DURATION
        )],
    )


def expire_in_place(state, window_key):
    if window_key == SECRET_KEY:
        state.secret_active = False
    elif window_key == MOON_KEY:
        state.moon_active = False
    else:
        raise ValueError(f'Unknown Reliquary of Truth window: {window_key}')


def expire_reliquary_of_truth(request, source_id, window='secret', *, explanation=None):
    """显式接口：``window`` 为 'secret' 或 'moon'。"""
    window_key = {'secret': SECRET_KEY, 'moon': MOON_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Reliquary of Truth',
        explanation=explanation,
        window=window,
    )


class ReliquaryOfTruth(EquipmentEffect):
    """真语秘匣：暴击率、在场战技精通与直接月绽放暴伤（共存时各 ×1.5）。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return trigger_secret_on_skill(context, request)

    def on_reaction_damage(self, context, request, event):
        return trigger_moon_on_direct_lunar_bloom(context, request, event)
