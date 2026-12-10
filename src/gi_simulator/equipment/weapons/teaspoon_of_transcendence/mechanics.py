"""超越之匙：常驻攻击力与重击叠加的星反应增伤；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, KEY, TRANSCENDENCE_NAME, STACK_DURATION, MAX_STACKS, STACK_INTERVAL, STACKS_KEY,
                         ICD_KEY)

STELLAR = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_passive_buffs(context):
    meta, _, _, (attack, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=context.character.id)]


def stellar_modifiers(context, request, damage):
    stacks = context.state.effect(SOURCE).stacks
    if damage.reaction not in STELLAR or not stacks:
        return {}
    meta, _, _, (_, per_stack) = resolve_weapon_properties(context.weapon)
    return {context.character.id: [ReactionModifier(name=f'{meta["name"]}·{TRANSCENDENCE_NAME}', reactions=set(STELLAR),
                                                    damage_bonus=per_stack * stacks)]}


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    if skill.damage_type != 'charged' or not hit_context.hit:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False, reason='stack_interval')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stack', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION),
                      StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=STACK_INTERVAL)])


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown A Teaspoon of Transcendence window: {key}')


def expire_teaspoon(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'stacks'（超越结束）或 'icd'（叠层间隔结束）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('A Teaspoon of Transcendence expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class TeaspoonOfTranscendence(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def prepare_reaction_damage(self, context, request, damage):
        return stellar_modifiers(context, request, damage)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
