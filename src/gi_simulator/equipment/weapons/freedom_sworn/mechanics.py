"""苍古自由之誓：常驻增伤、奋起之符与抗争之歌；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.actions import AppliedEffect
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, KEY, SONG_NAME, SIGILS_TO_TRIGGER, SIGIL_INTERVAL, SONG_DURATION, SIGIL_COOLDOWN,
                         SONG_DAMAGE_TYPES, MILLENNIAL_ATTACK_GROUP, MILLENNIAL_DAMAGE_GROUP, SIGIL_ICD_KEY,
                         COOLDOWN_KEY)


def collect_passive_buffs(context):
    meta, _, _, (damage_bonus, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], damage_bonus=damage_bonus), SOURCE, 'damage',
                      owner_id=context.character.id)]


def song_effects(context, request):
    _, _, _, (_, song_damage, song_attack) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    effects = []
    for index in range(len(request.party)):
        for effect_id, group, strength, buff in (
                ('freedomsworn.song_attack', MILLENNIAL_ATTACK_GROUP, song_attack,
                 Buff(name=f'{SONG_NAME}·攻击力', attack_percent=song_attack)),
                ('freedomsworn.song_damage', MILLENNIAL_DAMAGE_GROUP, song_damage,
                 Buff(name=f'{SONG_NAME}·增伤', damage_bonus=song_damage, damage_types=list(SONG_DAMAGE_TYPES)))):
            effects.append(AppliedEffect(
                effect_id=effect_id, exclusive_group=group, strength=strength, source_id=identity,
                target='member', target_index=index, duration=SONG_DURATION,
                buff=collected(buff, SOURCE, 'song', owner_id=identity),
                origin=effect_origin(SOURCE, 'song', identity)))
    return effects


def gain_sigil(context, request, event):
    identity = context.character.id
    # gcsim 订阅全部反应事件，燃烧只在开始时发出 OnBurning。
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.cooling or not state.sigil_ready:
        explain(SOURCE, 'sigil', owner_id=identity, triggered=False,
                reason='cooldown' if state.cooling else 'sigil_interval')
        return EquipmentEffects()
    new = state.model_copy(update={'sigil_ready': False})
    effects = EquipmentEffects(state_events=[
        StateEvent(source_id=identity, key=SIGIL_ICD_KEY, operation='refresh', duration=SIGIL_INTERVAL)])
    if state.sigils + 1 >= SIGILS_TO_TRIGGER:
        new = new.model_copy(update={'sigils': 0, 'cooling': True})
        explain(SOURCE, 'song', owner_id=identity, reaction=event.reaction.value, duration=SONG_DURATION)
        effects.applied_effects.extend(song_effects(context, request))
        effects.state_events.append(
            StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=SIGIL_COOLDOWN))
    else:
        new = new.model_copy(update={'sigils': state.sigils + 1})
        explain(SOURCE, 'sigil', owner_id=identity, reaction=event.reaction.value, sigils=new.sigils)
    effects.state_changes.append(StateChange(identity, SOURCE, new))
    return effects


def expire_in_place(state, key):
    if key == SIGIL_ICD_KEY:
        state.sigil_ready = True
    elif key == COOLDOWN_KEY:
        state.cooling = False
    else:
        raise ValueError(f'Unknown Freedom-Sworn window: {key}')


def expire_freedom(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'sigil'（0.5 秒限频结束）或 'cooldown'（二十秒冷却结束）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Freedom-Sworn expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'sigil': SIGIL_ICD_KEY, 'cooldown': COOLDOWN_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class FreedomSworn(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return gain_sigil(context, request, event)
