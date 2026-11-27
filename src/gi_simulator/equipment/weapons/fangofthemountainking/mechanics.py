"""山王长牙：悬木祝赐的获取与元素战技 / 元素爆发增伤；返回描述，不修改调用方状态。

gcsim 监听 OnBurning（只在燃烧开始时发出）与 OnBurgeon，不区分触发者；元素战技获取要求装备者在场。增伤在命中时
按当时的层数读取（gcsim AttackMod）。
"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, KEY, STACK_NAME, MAX_STACKS, STACK_DURATION, SKILL_INTERVAL, REACTION_INTERVAL,
                         REACTION_STACKS, DAMAGE_TYPES)

PREFIX = 'fangofthemountainking.'
SKILL_KEY = f'{PREFIX}skill'
REACTION_KEY = f'{PREFIX}reaction'


def slot_key(slot):
    return f'{PREFIX}stack{slot}'


def _refresh(identity, key, duration):
    return StateEvent(source_id=identity, key=key, operation='refresh', duration=duration)


def _add_stacks(context, state, count, gate_key, gate_update, gate_duration, reason):
    identity = context.character.id
    slots, slot = list(state.slots), state.next_slot
    events = [_refresh(identity, gate_key, gate_duration)]
    for _ in range(count):
        slots[slot] = True
        events.append(_refresh(identity, slot_key(slot), STACK_DURATION))
        slot = (slot + 1) % MAX_STACKS
    new = state.model_copy(update={'slots': slots, 'next_slot': slot, **gate_update})
    explain(SOURCE, 'stacks', owner_id=identity, reason=reason, gained=count, stacks=sum(slots))
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events)


def skill_stack(context, request, skill, result, hit_context):
    index = next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)
    state = context.state.effect(SOURCE)
    if (skill.damage_type != 'skill' or not hit_context.hit or request.caster_index != index
            or request.active_index != index or not state.skill_ready):
        return EquipmentEffects()
    return _add_stacks(context, state, 1, SKILL_KEY, {'skill_ready': False}, SKILL_INTERVAL, 'skill_hit')


def reaction_stack(context, request, event):
    if not isinstance(event, ReactionEvent):
        return EquipmentEffects()
    if not (event.reaction == Reaction.BURGEON or (event.reaction == Reaction.BURNING and not event.ongoing)):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.reaction_ready:
        explain(SOURCE, 'stacks', owner_id=context.character.id, triggered=False, reason='reaction_interval')
        return EquipmentEffects()
    return _add_stacks(context, state, REACTION_STACKS, REACTION_KEY, {'reaction_ready': False}, REACTION_INTERVAL,
                       event.reaction.value)


def stack_bonus(context, request, skill, hit_context):
    stacks = sum(context.state.effect(SOURCE).slots)
    if skill.damage_type not in DAMAGE_TYPES or not stacks:
        return []
    meta, _, _, (per_stack,) = resolve_weapon_properties(context.weapon)
    buff = Buff(name=f'{meta["name"]}·{STACK_NAME}×{stacks}', damage_bonus=per_stack * stacks,
                damage_types=list(DAMAGE_TYPES))
    return [collected(buff, SOURCE, 'bonus', owner_id=context.character.id)]


def expire_in_place(state, key):
    if key == SKILL_KEY:
        state.skill_ready = True
    elif key == REACTION_KEY:
        state.reaction_ready = True
    elif key.startswith(f'{PREFIX}stack'):
        slots = list(state.slots)
        slots[int(key.removeprefix(f'{PREFIX}stack'))] = False
        state.slots = slots
    else:
        raise ValueError(f'Unknown Fang of the Mountain King window: {key}')


def expire_fang(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'stack0'～'stack5'（单层到期）、'skill' 或 'reaction'（获取限频）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Fang of the Mountain King expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, window if window.startswith(PREFIX) else f'{PREFIX}{window}')
        explain(SOURCE, 'clear', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class Fangofthemountainking(EquipmentEffect):
    def on_event(self, context, request, event):
        return reaction_stack(context, request, event)

    def hit_buffs(self, context, request, skill, hit_context):
        return stack_bonus(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return skill_stack(context, request, skill, result, hit_context)
