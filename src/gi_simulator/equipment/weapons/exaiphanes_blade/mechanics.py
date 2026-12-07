"""星锋剑：旅行者装备时的暴伤与命中后的攻击力、回能；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import EnergyEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (SOURCE, KEY, PASSIVE_NAME, TRAVELER_IDS, RESONANCE_CRIT_DAMAGE, RESONANCE_FROM_REFINEMENT,
                         RESONATED_ELEMENTS, BUFF_DURATION, COOLDOWN, WINDOW_KEY, COOLDOWN_KEY)


def is_traveler(character):
    return character.id in TRAVELER_IDS


def collect_passive_buffs(context):
    identity = context.character.id
    if not is_traveler(context.character):
        observe(SOURCE, 'crit_damage', owner_id=identity, reason='not_traveler')
        return []
    meta, _, _, (attack, _) = resolve_weapon_properties(context.weapon)
    buffs = []
    if context.weapon.refinement >= RESONANCE_FROM_REFINEMENT:
        buffs.append(collected(Buff(name=f'{meta["name"]}·元素共鸣×{RESONATED_ELEMENTS}',
                                    crit_damage=RESONANCE_CRIT_DAMAGE * RESONATED_ELEMENTS),
                               SOURCE, 'crit_damage', owner_id=identity))
    if context.state.effect(SOURCE).window:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=attack), SOURCE, 'hit',
                               owner_id=identity))
    return buffs


def on_traveler_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit or not is_traveler(context.character):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        return EquipmentEffects()
    meta, _, _, (_, energy) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'hit', owner_id=identity, duration=BUFF_DURATION, energy=energy)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'window': True, 'ready': False}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BUFF_DURATION),
                      StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=COOLDOWN)],
        energy_events=[EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity, amount=energy,
                                   reason=meta['name'])])


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.window = False
    elif key == COOLDOWN_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Exaiphanes Blade window: {key}')


def expire_exaiphanes(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'window'（攻击力提升结束）或 'cooldown'（冷却结束）；返回新请求。"""
    key = {'window': WINDOW_KEY, 'cooldown': COOLDOWN_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Exaiphanes Blade', explanation=explanation, window=window)


class ExaiphanesBlade(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_traveler_hit(context, request, skill, result, hit_context)
