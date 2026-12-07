"""松籁响起之时：常驻攻击力、低语之符与揭旗之歌；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.actions import AppliedEffect
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    SOURCE, KEY, SONG_NAME, SIGILS_TO_TRIGGER, SIGIL_INTERVAL, SONG_DURATION, SIGIL_COOLDOWN,
    SIGIL_DAMAGE_TYPES, MILLENNIAL_ATTACK_GROUP, SIGIL_ICD_KEY, COOLDOWN_KEY, SONG_WINDOW_KEY,
)


def collect_passive_buffs(context):
    meta, _, _, (attack, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack',
                      owner_id=context.character.id)]


def song_effects(context, request):
    _, _, _, (_, _, song_attack) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    effects = []
    for index in range(len(request.party)):
        effects.append(AppliedEffect(
            effect_id='songofbrokenpines.song_attack',
            exclusive_group=MILLENNIAL_ATTACK_GROUP,
            strength=song_attack,
            source_id=identity,
            target='member',
            target_index=index,
            duration=SONG_DURATION,
            buff=collected(Buff(name=f'{SONG_NAME}·攻击力', attack_percent=song_attack),
                           SOURCE, 'song', owner_id=identity),
            origin=effect_origin(SOURCE, 'song', identity),
        ))
    return effects


def gain_sigil(context, request, skill, result, hit_context):
    if not hit_context.hit or skill.damage_type not in SIGIL_DAMAGE_TYPES:
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        explain(SOURCE, 'sigil', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.cooling or not state.sigil_ready:
        explain(SOURCE, 'sigil', owner_id=identity, triggered=False,
                reason='cooldown' if state.cooling else 'sigil_interval')
        return EquipmentEffects()
    new = state.model_copy(update={'sigil_ready': False})
    effects = EquipmentEffects(state_events=[
        StateEvent(source_id=identity, key=SIGIL_ICD_KEY, operation='refresh', duration=SIGIL_INTERVAL),
    ])
    if state.sigils + 1 >= SIGILS_TO_TRIGGER:
        new = new.model_copy(update={'sigils': 0, 'cooling': True, 'song_active': True})
        explain(SOURCE, 'song', owner_id=identity, duration=SONG_DURATION)
        effects.applied_effects.extend(song_effects(context, request))
        effects.state_events.extend([
            StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=SIGIL_COOLDOWN),
            StateEvent(source_id=identity, key=SONG_WINDOW_KEY, operation='refresh', duration=SONG_DURATION),
        ])
    else:
        new = new.model_copy(update={'sigils': state.sigils + 1})
        explain(SOURCE, 'sigil', owner_id=identity, sigils=new.sigils)
    effects.state_changes.append(StateChange(identity, SOURCE, new))
    return effects


def expire_in_place(state, key):
    if key == SIGIL_ICD_KEY:
        state.sigil_ready = True
    elif key == COOLDOWN_KEY:
        state.cooling = False
    elif key == SONG_WINDOW_KEY:
        state.song_active = False
    else:
        raise ValueError(f'Unknown Song of Broken Pines window: {key}')


def expire_pines(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'sigil'、'cooldown' 或 'song'；返回新请求。"""
    key = {'sigil': SIGIL_ICD_KEY, 'cooldown': COOLDOWN_KEY, 'song': SONG_WINDOW_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Song of Broken Pines', explanation=explanation, window=window)


class SongOfBrokenPines(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_sigil(context, request, skill, result, hit_context)
