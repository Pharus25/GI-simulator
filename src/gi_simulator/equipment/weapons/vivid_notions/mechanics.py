"""溢彩心念：攻击力加成、下落/战技爆发触发下落暴伤、坠地命中 0.1 秒后解除。"""
from gi_simulator.models import Buff, SkillAction
from gi_simulator.models.events import StateEvent
from gi_simulator.skills.plunge import collision_key
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    CLEAR_DELAY,
    CLEAR_KEY,
    KEY,
    PLUNGE_KEY,
    PLUNGE_NAME,
    SKILL_BURST_KEY,
    SKILL_BURST_NAME,
    SOURCE,
)


def _is_plunge_cast(request):
    action = request.action
    if isinstance(action, SkillAction):
        if collision_key(action.key) is not None:
            return True
        return action.key.startswith('driftcloud_wave')
    return getattr(action, 'damage_type', None) == 'plunge'


def collect_passive_buffs(context):
    meta, _, _, (atk_pct, plunge_cd, sb_cd) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    state = context.state.effect(SOURCE)
    buffs = [
        collected(
            Buff(name=meta['name'], attack_percent=atk_pct),
            SOURCE,
            'atk',
            owner_id=identity,
        )
    ]
    if state.plunge_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PLUNGE_NAME}',
                crit_damage=plunge_cd,
                damage_types=['plunge'],
            ),
            SOURCE,
            'plunge_cd',
            owner_id=identity,
        ))
    if state.skill_burst_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{SKILL_BURST_NAME}',
                crit_damage=sb_cd,
                damage_types=['plunge'],
            ),
            SOURCE,
            'plunge_cd',
            owner_id=identity,
        ))
    return buffs


def trigger_on_cast(context, request):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    kind = cast_kind(request)
    is_plunge = _is_plunge_cast(request)
    if kind not in ('skill', 'burst') and not is_plunge:
        return EquipmentEffects()

    updates = {}
    state_events = []
    if is_plunge:
        if not state.plunge_active:
            updates['plunge_active'] = True
        state_events.append(StateEvent(
            source_id=identity, key=PLUNGE_KEY, operation='refresh', duration=BUFF_DURATION
        ))
    if kind in ('skill', 'burst'):
        if not state.skill_burst_active:
            updates['skill_burst_active'] = True
        state_events.append(StateEvent(
            source_id=identity, key=SKILL_BURST_KEY, operation='refresh', duration=BUFF_DURATION
        ))

    new_state = state.model_copy(update=updates) if updates else state
    state_changes = [StateChange(identity, SOURCE, new_state)] if updates else []
    explain(SOURCE, 'cast', owner_id=identity, plunge=is_plunge, cast_kind=kind)
    return EquipmentEffects(state_changes=state_changes, state_events=state_events)


def schedule_clear_on_hit(context, request, skill, result, hit_context):
    if not hit_context.hit:
        return EquipmentEffects()
    if skill.damage_type != 'plunge':
        return EquipmentEffects()
    if skill.source is not None and skill.source.key.endswith('plunge_collision'):
        return EquipmentEffects()
    identity = context.character.id
    explain(SOURCE, 'hit', owner_id=identity, skill=skill.source.key if skill.source else None)
    return EquipmentEffects(
        state_events=[StateEvent(
            source_id=identity, key=CLEAR_KEY, operation='refresh', duration=CLEAR_DELAY
        )]
    )


def expire_in_place(state, window_key):
    if window_key == PLUNGE_KEY:
        state.plunge_active = False
    elif window_key == SKILL_BURST_KEY:
        state.skill_burst_active = False
    elif window_key == CLEAR_KEY:
        state.plunge_active = False
        state.skill_burst_active = False
    else:
        raise ValueError(f'Unknown Vivid Notions window: {window_key}')


def expire_vivid_notions(request, source_id, window='clear', *, explanation=None):
    """显式接口：``window`` 为 'plunge'、'skill_burst' 或 'clear'。"""
    window_key = {
        'plunge': PLUNGE_KEY,
        'skill_burst': SKILL_BURST_KEY,
        'clear': CLEAR_KEY,
    }.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Vivid Notions',
        explanation=explanation,
        window=window,
    )


class VividNotions(EquipmentEffect):
    """溢彩心念：攻击力、下落/战技爆发触发下落暴伤与坠地命中 0.1 秒后解除。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return trigger_on_cast(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return schedule_clear_on_hit(context, request, skill, result, hit_context)
