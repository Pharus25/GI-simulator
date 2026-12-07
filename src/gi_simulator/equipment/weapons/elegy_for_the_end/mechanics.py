"""终末嗟叹之诗：常驻精通、追思之符与别离之歌；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.actions import AppliedEffect
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    COOLDOWN_KEY,
    KEY,
    MILLENNIAL_ATTACK_GROUP,
    MILLENNIAL_EM_GROUP,
    SIGIL_COOLDOWN,
    SIGIL_DAMAGE_TYPES,
    SIGIL_ICD_KEY,
    SIGIL_INTERVAL,
    SIGILS_TO_TRIGGER,
    SONG_DURATION,
    SONG_NAME,
    SOURCE,
)


def collect_passive_buffs(context):
    meta, _, _, (mastery, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], elemental_mastery=mastery), SOURCE, 'mastery',
                      owner_id=context.character.id)]


def song_effects(context, request):
    _, _, _, (_, song_em, song_attack) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    effects = []
    for index in range(len(request.party)):
        for effect_id, group, strength, buff in (
            ('elegyfortheend.song_em', MILLENNIAL_EM_GROUP, song_em,
             Buff(name=f'{SONG_NAME}·元素精通', elemental_mastery=song_em)),
            ('elegyfortheend.song_attack', MILLENNIAL_ATTACK_GROUP, song_attack,
             Buff(name=f'{SONG_NAME}·攻击力', attack_percent=song_attack)),
        ):
            effects.append(AppliedEffect(
                effect_id=effect_id,
                exclusive_group=group,
                strength=strength,
                source_id=identity,
                target='member',
                target_index=index,
                duration=SONG_DURATION,
                buff=collected(buff, SOURCE, 'song', owner_id=identity),
                origin=effect_origin(SOURCE, 'song', identity),
            ))
    return effects


def gain_sigil(context, request, skill, result, hit_context):
    if not hit_context.hit or skill.damage_type not in SIGIL_DAMAGE_TYPES:
        return EquipmentEffects()
    identity = context.character.id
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
        new = new.model_copy(update={'sigils': 0, 'cooling': True})
        explain(SOURCE, 'song', owner_id=identity, duration=SONG_DURATION)
        effects.applied_effects.extend(song_effects(context, request))
        effects.state_events.append(
            StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=SIGIL_COOLDOWN),
        )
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
    else:
        raise ValueError(f'Unknown Elegy for the End window: {key}')


def expire_elegy(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'sigil' 或 'cooldown'；返回新请求。"""
    key = {'sigil': SIGIL_ICD_KEY, 'cooldown': COOLDOWN_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Elegy for the End', explanation=explanation, window=window)


class ElegyForTheEnd(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_sigil(context, request, skill, result, hit_context)
