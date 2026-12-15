"""霜辰：在场重击或元素战技命中敌人后，各自独立提供 10 秒元素精通提升。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_SECONDS, CA_KEY, KEY, PASSIVE_NAME, SKILL_KEY, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.ca_active and not state.skill_active:
        return []
    meta, _, _, (ca_em, skill_em) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.ca_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·重击', elemental_mastery=ca_em),
            SOURCE, 'ca', owner_id=identity,
        ))
    if state.skill_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·战技', elemental_mastery=skill_em),
            SOURCE, 'skill', owner_id=identity,
        ))
    return buffs


def on_enemy_hit(context, request, skill, result, hit_context):
    if not hit_context.hit:
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        if skill.damage_type in ('charged', 'skill'):
            observe(SOURCE, 'ca' if skill.damage_type == 'charged' else 'skill',
                    owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if skill.damage_type == 'charged':
        explain(SOURCE, 'ca', owner_id=identity, duration=BUFF_SECONDS)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ca_active': True}))],
            state_events=[StateEvent(source_id=identity, key=CA_KEY, operation='refresh', duration=BUFF_SECONDS)],
        )
    if skill.damage_type == 'skill':
        explain(SOURCE, 'skill', owner_id=identity, duration=BUFF_SECONDS)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'skill_active': True}))],
            state_events=[StateEvent(source_id=identity, key=SKILL_KEY, operation='refresh', duration=BUFF_SECONDS)],
        )
    return EquipmentEffects()


def expire_in_place(state, key):
    if key == CA_KEY:
        state.ca_active = False
    elif key == SKILL_KEY:
        state.skill_active = False
    else:
        raise ValueError(f'Unknown Dawning Frost window: {key}')


def expire_dawning_frost(request, source_id, window='ca', *, explanation=None):
    """显式接口：``window`` 为 'ca' 或 'skill'；返回新请求。"""
    key = {'ca': CA_KEY, 'skill': SKILL_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Dawning Frost', explanation=explanation, window=window,
    )


class DawningFrost(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_enemy_hit(context, request, skill, result, hit_context)
