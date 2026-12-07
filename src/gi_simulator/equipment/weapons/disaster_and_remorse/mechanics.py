"""灾悔：施放战技触发「纷争之途」「无赦」「无愈」，命中互相延长，退场解除。"""
from gi_simulator.catalog.affiliations import secret_rite
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    COOLDOWN_KEY,
    COOLDOWN_SECONDS,
    EXTEND_DURATION,
    EXTEND_ICD,
    IRREPARABLE_KEY,
    IRREPARABLE_NAME,
    KEY,
    NA_CA_ICD_KEY,
    PATH_DURATION,
    PATH_KEY,
    RITE_MULTIPLIER,
    SKILL_BURST_ICD_KEY,
    SOURCE,
    UNFORGIVABLE_KEY,
    UNFORGIVABLE_NAME,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not (state.unforgivable or state.irreparable):
        return []
    meta, _, _, (na_ca_bonus, skill_burst_bonus) = resolve_weapon_properties(context.weapon)
    mult = RITE_MULTIPLIER if state.rite else 1.0
    buffs = []
    if state.unforgivable:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{UNFORGIVABLE_NAME}',
                damage_bonus=na_ca_bonus * mult,
                damage_types=['normal', 'charged'],
            ),
            SOURCE,
            'trigger',
            owner_id=context.character.id,
        ))
    if state.irreparable:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{IRREPARABLE_NAME}',
                damage_bonus=skill_burst_bonus * mult,
                damage_types=['skill', 'burst'],
            ),
            SOURCE,
            'trigger',
            owner_id=context.character.id,
        ))
    return buffs


def trigger_on_skill(context, request):
    identity = context.character.id
    if (cast_kind(request) != 'skill' or request.followup is not None
            or request.party[request.active_index].character.id != identity):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'trigger', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    rite = secret_rite(request.party)
    new_state = state.model_copy(update={
        'path_of_conflict': True,
        'unforgivable': True,
        'irreparable': True,
        'rite': rite,
        'ready': False,
    })
    explain(SOURCE, 'trigger', owner_id=identity, duration=PATH_DURATION, rite=rite)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=PATH_KEY, operation='refresh', duration=PATH_DURATION),
            StateEvent(source_id=identity, key=UNFORGIVABLE_KEY, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=IRREPARABLE_KEY, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=COOLDOWN_SECONDS),
        ],
    )


def extend_on_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.path_of_conflict:
        return EquipmentEffects()
    if skill.damage_type in ('normal', 'charged'):
        if not state.na_ca_ready or not state.irreparable:
            return EquipmentEffects()
        new_state = state.model_copy(update={'na_ca_ready': False})
        explain(SOURCE, 'extend', owner_id=identity, target='irreparable', duration=EXTEND_DURATION)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[
                StateEvent(source_id=identity, key=IRREPARABLE_KEY, operation='extend', duration=EXTEND_DURATION),
                StateEvent(source_id=identity, key=NA_CA_ICD_KEY, operation='refresh', duration=EXTEND_ICD),
            ],
        )
    if skill.damage_type in ('skill', 'burst'):
        if not state.skill_burst_ready or not state.unforgivable:
            return EquipmentEffects()
        new_state = state.model_copy(update={'skill_burst_ready': False})
        explain(SOURCE, 'extend', owner_id=identity, target='unforgivable', duration=EXTEND_DURATION)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[
                StateEvent(source_id=identity, key=UNFORGIVABLE_KEY, operation='extend', duration=EXTEND_DURATION),
                StateEvent(source_id=identity, key=SKILL_BURST_ICD_KEY, operation='refresh', duration=EXTEND_ICD),
            ],
        )
    return EquipmentEffects()


def clear_active_in_place(state):
    state.path_of_conflict = False
    state.unforgivable = False
    state.irreparable = False
    state.rite = False


def clear_on_transition(context, request, next_active_index):
    identity = context.character.id
    if request.party[next_active_index].character.id == identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not (state.path_of_conflict or state.unforgivable or state.irreparable):
        return EquipmentEffects()
    new_state = state.model_copy(update={
        'path_of_conflict': False,
        'unforgivable': False,
        'irreparable': False,
        'rite': False,
    })
    explain(SOURCE, 'leave', owner_id=identity)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new_state)])


def expire_in_place(state, window_key):
    if window_key == PATH_KEY:
        clear_active_in_place(state)
    elif window_key == UNFORGIVABLE_KEY:
        state.unforgivable = False
    elif window_key == IRREPARABLE_KEY:
        state.irreparable = False
    elif window_key == COOLDOWN_KEY:
        state.ready = True
    elif window_key == NA_CA_ICD_KEY:
        state.na_ca_ready = True
    elif window_key == SKILL_BURST_ICD_KEY:
        state.skill_burst_ready = True
    else:
        raise ValueError(f'Unknown Disaster and Remorse window: {window_key}')


def expire_disaster_and_remorse(request, source_id, window='path', *, explanation=None):
    """显式接口：到期指定窗口；返回新请求。"""
    window_key = {
        'path': PATH_KEY,
        'unforgivable': UNFORGIVABLE_KEY,
        'irreparable': IRREPARABLE_KEY,
        'cooldown': COOLDOWN_KEY,
        'na_ca_icd': NA_CA_ICD_KEY,
        'skill_burst_icd': SKILL_BURST_ICD_KEY,
    }.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Disaster and Remorse',
        explanation=explanation,
        window=window,
    )


class DisasterAndRemorse(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 只读，触发在 on_cast，延长在 on_hit，退场在 on_transition。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return trigger_on_skill(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return extend_on_hit(context, request, skill, result, hit_context)

    def on_transition(self, context, request, next_active_index):
        return clear_on_transition(context, request, next_active_index)
