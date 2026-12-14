"""钟剑：装备者受击扣血生成护盾，处于护盾庇护下时造成的伤害提升。"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from gi_simulator.models.events import ShieldEndEvent, ShieldEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ICD_KEY,
    KEY,
    PASSIVE_NAME,
    SHIELD_DURATION,
    SHIELD_KEY,
    SOURCE,
)


def party_shielded_buffs(context, request, index):
    identity = context.character.id
    holder_index = next((i for i, m in enumerate(request.party) if m.character.id == identity), None)
    if holder_index is None or index != holder_index:
        return []
    state = context.state.effect(SOURCE)
    if not (state.shield_active or (request.shielded and request.active_index == holder_index)):
        observe(SOURCE, 'damage_bonus', owner_id=identity, reason='not_shielded')
        return []
    meta, _, _, (_, _, dmg_bonus) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=dmg_bonus),
        SOURCE, 'damage_bonus', owner_id=identity,
    )]


def trigger_shield(context, request, events):
    """装备者受到伤害并实际扣血时生成护盾（45 秒限频）。"""
    identity = context.character.id
    if not any(e.reason == 'damage' and e.target_id == identity and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'shield', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    _, _, _, (shield_pct, cd_seconds, _) = resolve_weapon_properties(context.weapon)
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    max_hp = resolve_member_stats(request, index)['hp']
    absorption = max_hp * shield_pct / 100
    new_state = state.model_copy(update={'shield_active': True, 'ready': False})
    explain(SOURCE, 'shield', owner_id=identity, absorption=absorption, duration=SHIELD_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=cd_seconds)],
        emitted_events=[ShieldEvent(
            source_id=identity,
            target_id=identity,
            protects='target',
            key=SHIELD_KEY,
            absorption=absorption,
            duration=SHIELD_DURATION,
        )],
    )


def handle_shield_end(context, request, event):
    identity = context.character.id
    if not isinstance(event, ShieldEndEvent) or event.key != SHIELD_KEY or event.target_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.shield_active:
        return EquipmentEffects()
    new_state = state.model_copy(update={'shield_active': False})
    explain(SOURCE, 'expiry', owner_id=identity, reason=event.reason)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new_state)])


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.ready = True
    elif key == SHIELD_KEY:
        state.shield_active = False
    else:
        raise ValueError(f'Unknown The Bell window: {key}')


def expire_the_bell(request, source_id, window='icd', *, explanation=None):
    """显式接口：``window`` 为 'icd'（45 秒限频结束）或 'shield'（护盾结束）；返回新请求。"""
    key = {'icd': ICD_KEY, 'shield': SHIELD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='The Bell', explanation=explanation, window=window,
    )


class TheBell(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return party_shielded_buffs(context, request, index)

    def on_health_events(self, context, request, events):
        return trigger_shield(context, request, events)

    def on_event(self, context, request, event):
        return handle_shield_end(context, request, event)
