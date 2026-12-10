"""黎明破晓之史：普攻/战技/爆发三组独立 6 层增伤、每秒衰减与命中前刷新叠层。"""
from gi_simulator.catalog.affiliations import secret_rite
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BASE_STACK_GAIN,
    BURST_DECAY_KEY,
    BURST_ICD_KEY,
    DECAY_INTERVAL,
    HIT_ICD,
    KEY,
    MAX_STACKS,
    NORMAL_DECAY_KEY,
    NORMAL_ICD_KEY,
    RITE_STACK_GAIN,
    SKILL_DECAY_KEY,
    SKILL_ICD_KEY,
    SOURCE,
)

_CATEGORIES = {
    'normal': ('normal_stacks', 'normal_icd_ready', NORMAL_DECAY_KEY, NORMAL_ICD_KEY, '普攻'),
    'skill': ('skill_stacks', 'skill_icd_ready', SKILL_DECAY_KEY, SKILL_ICD_KEY, '战技'),
    'burst': ('burst_stacks', 'burst_icd_ready', BURST_DECAY_KEY, BURST_ICD_KEY, '爆发'),
}


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, (_, _, per_stack, _, _) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = []
    for damage_type, (stack_field, _, _, _, label) in _CATEGORIES.items():
        stacks = getattr(state, stack_field)
        if stacks <= 0:
            continue
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{label}×{stacks}',
                damage_bonus=per_stack * stacks,
                damage_types=[damage_type],
            ),
            SOURCE,
            'buffs',
            owner_id=owner,
        ))
    return buffs


def gain_stack_on_hit(context, request, skill, hit_context):
    if not hit_context.hit:
        return None
    identity = context.character.id
    if request.party[request.caster_index].character.id != identity:
        return None
    category = _CATEGORIES.get(skill.damage_type)
    if category is None:
        return None
    stack_field, icd_field, decay_key, icd_key, _ = category
    state = context.state.effect(SOURCE)
    if not getattr(state, icd_field):
        return None

    rite = secret_rite(request.party)
    updates = {icd_field: False}
    events = [StateEvent(source_id=identity, key=icd_key, operation='refresh', duration=HIT_ICD)]
    if rite:
        for cat_stack_field, _, cat_decay_key, _, _ in _CATEGORIES.values():
            updates[cat_stack_field] = min(MAX_STACKS, getattr(state, cat_stack_field) + RITE_STACK_GAIN)
            events.append(StateEvent(source_id=identity, key=cat_decay_key, operation='refresh', duration=DECAY_INTERVAL))
    else:
        updates[stack_field] = min(MAX_STACKS, getattr(state, stack_field) + BASE_STACK_GAIN)
        events.append(StateEvent(source_id=identity, key=decay_key, operation='refresh', duration=DECAY_INTERVAL))

    new_state = state.model_copy(update=updates)
    explain(SOURCE, 'hit', owner_id=identity, damage_type=skill.damage_type, stacks=new_state.model_dump(), rite=rite)
    return HitModifier(
        effects=EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=events,
        )
    )


def expire_in_place(state, window_key):
    if window_key == NORMAL_DECAY_KEY:
        state.normal_stacks = max(0, state.normal_stacks - 1)
    elif window_key == SKILL_DECAY_KEY:
        state.skill_stacks = max(0, state.skill_stacks - 1)
    elif window_key == BURST_DECAY_KEY:
        state.burst_stacks = max(0, state.burst_stacks - 1)
    elif window_key == NORMAL_ICD_KEY:
        state.normal_icd_ready = True
    elif window_key == SKILL_ICD_KEY:
        state.skill_icd_ready = True
    elif window_key == BURST_ICD_KEY:
        state.burst_icd_ready = True
    else:
        raise ValueError(f'Unknown The Daybreak Chronicles window: {window_key}')


def expire_the_daybreak_chronicles(request, source_id, window='normal_decay', *, explanation=None):
    """显式接口：``window`` 为 'normal_decay'/'skill_decay'/'burst_decay'/'normal_icd'/'skill_icd'/'burst_icd'。"""
    window_key = {
        'normal_decay': NORMAL_DECAY_KEY,
        'skill_decay': SKILL_DECAY_KEY,
        'burst_decay': BURST_DECAY_KEY,
        'normal_icd': NORMAL_ICD_KEY,
        'skill_icd': SKILL_ICD_KEY,
        'burst_icd': BURST_ICD_KEY,
    }.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='The Daybreak Chronicles',
        explanation=explanation,
        window=window,
    )


class TheDaybreakChronicles(EquipmentEffect):
    """黎明破晓之史：普攻/战技/爆发各自计层，命中前刷新衰减并加层。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_hit(self, context, request, skill, hit_context):
        return gain_stack_on_hit(context, request, skill, hit_context)
