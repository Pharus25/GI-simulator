"""昔时之歌：治疗记录的渴盼与其后的彼时的浪潮；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import trace_scope
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffUsage
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, effect_origin
from .definition import (SOURCE, KEY, WAVES_NAME, YEARNING_DURATION, WAVES_DURATION, WAVES_HITS, DAMAGE_RATIO,
                         MAX_RECORDED, WAVE_DAMAGE_TYPES, YEARNING_KEY, WAVES_KEY)
from .models import SongOfDaysPastState


def holders(request):
    return [m for m in request.party if m.artifacts is not None and m.artifacts.sets.get(KEY, 0) >= 4]


def song_state(request, member):
    return request.equipment_states.get(member.character.id, EquipmentState()).effect(SOURCE)


def record_healing(context, request, healings):
    """记入正在进行的渴盼（任一装备者的），否则由本装备者开始新的渴盼。"""
    identity = context.character.id
    amount = sum(h.healing.amount for h in healings)
    if amount <= 0:
        return EquipmentEffects()
    owner = next((m for m in holders(request) if song_state(request, m).yearning), None)
    effects = EquipmentEffects()
    if owner is None:
        owner_id, state = identity, context.state.effect(SOURCE).model_copy(update={'yearning': True, 'recorded': 0})
        effects.state_events.append(StateEvent(source_id=identity, key=YEARNING_KEY, operation='refresh',
                                               duration=YEARNING_DURATION))
    else:
        owner_id, state = owner.character.id, song_state(request, owner)
    state = state.model_copy(update={'recorded': min(MAX_RECORDED, state.recorded + amount)})
    explain(SOURCE, 'yearning', owner_id=identity, recorder=owner_id, healing=amount, recorded=state.recorded)
    effects.state_changes.append(StateChange(owner_id, SOURCE, state))
    return effects


def convert_in_place(state):
    """渴盼结束：转为彼时的浪潮；返回是否需要安排十秒到期。"""
    state.waves, state.wave_damage = (WAVES_HITS, state.recorded * DAMAGE_RATIO) if state.recorded else (0, 0)
    state.yearning, state.recorded = False, 0
    return bool(state.waves)


def wave_hit(context, request, skill, hit_context):
    state = context.state.effect(SOURCE)
    identity = context.character.id
    if (not state.waves or request.caster_index != request.active_index or skill.damage_type not in WAVE_DAMAGE_TYPES
            or not hit_context.hit):
        return None
    remaining = state.waves - 1
    new = state.model_copy(update={'waves': remaining, 'wave_damage': state.wave_damage if remaining else 0})
    explain(SOURCE, 'waves', owner_id=identity, damage=state.wave_damage, remaining=remaining)
    effects = EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)])
    if not remaining:
        effects.state_events.append(StateEvent(source_id=identity, key=WAVES_KEY, operation='clear'))
    usage = BuffUsage(name=f'昔时之歌·{WAVES_NAME}', origin=effect_origin(SOURCE, 'waves', identity),
                      recipient_id=request.party[request.caster_index].character.id,
                      values={'additive_base_damage': state.wave_damage}, category='modifier')
    return HitModifier(additive_base_damage=state.wave_damage, usages=[usage], effects=effects)


def expire_in_place(state, key):
    if key == YEARNING_KEY:
        return convert_in_place(state)
    if key == WAVES_KEY:
        state.waves, state.wave_damage = 0, 0
        return False
    raise ValueError(f'Unknown Song of Days Past window: {key}')


def expire_song(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'yearning'（渴盼结束，转为彼时的浪潮）或 'waves'（彼时的浪潮结束）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Song of Days Past expiry requires a four-piece holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'yearning': YEARNING_KEY, 'waves': WAVES_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class SongOfDaysPast(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现渴盼与彼时的浪潮。"""

    def after_healing(self, context, request, healings):
        return record_healing(context, request, healings)

    def party_hit(self, context, request, skill, hit_context):
        return wave_hit(context, request, skill, hit_context)
