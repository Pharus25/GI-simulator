"""黑岩系列武器：击败敌人后独立计时叠层提升攻击力；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, InputChange, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import MAX_STACKS, PASSIVE_NAME, STACK_DURATION, STACK_KEY_PREFIX
from .models import BlackcliffInputs


def collect_passive_buffs(context):
    source = f'weapon:{context.weapon.key}'
    meta, _, _, (attack_per_stack,) = resolve_weapon_properties(context.weapon)
    stacks = sum(context.state.effect(source).slots)
    if not stacks:
        return []
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}', attack_percent=attack_per_stack * stacks),
        source, 'attack', owner_id=context.character.id,
    )]


def trigger_defeat_stack(context, request, skill, result, hit_context):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    inputs = request.equipment_inputs.get(identity, {}).get(source)
    if not (inputs and inputs.enemy_defeated):
        return EquipmentEffects()
    consumed = [InputChange(identity, source, BlackcliffInputs(enemy_defeated=False))]
    if context.off_field:
        explain(source, 'attack', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects(input_changes=consumed)
    state = context.state.effect(source)
    slot = state.next_slot
    new_slots = list(state.slots)
    new_slots[slot] = True
    new_next = (slot + 1) % MAX_STACKS
    new_state = state.model_copy(update={'slots': new_slots, 'next_slot': new_next})
    explain(source, 'attack', owner_id=identity, stacks=sum(new_slots), slot=slot, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new_state)],
        input_changes=consumed,
        state_events=[StateEvent(
            source_id=identity,
            key=f'{STACK_KEY_PREFIX}{slot}',
            operation='refresh',
            duration=STACK_DURATION,
        )],
    )


def expire_in_place(state, key):
    if not key.startswith(STACK_KEY_PREFIX):
        raise ValueError(f'Unknown Blackcliff window: {key}')
    suffix = key[len(STACK_KEY_PREFIX):]
    if suffix not in ('0', '1', '2'):
        raise ValueError(f'Unknown Blackcliff slot: {key}')
    state.slots[int(suffix)] = False


def expire_blackcliff(request, source_id, slot=0, *, key='blackclifflongsword', explanation=None):
    """显式接口：单层 30 秒持续时间结束；返回新请求。"""
    window_key = slot if isinstance(slot, str) and slot.startswith(STACK_KEY_PREFIX) else f'{STACK_KEY_PREFIX}{slot}'
    return update_holder_state(
        request, source_id, f'weapon:{key}', key, lambda s: expire_in_place(s, window_key),
        label='Blackcliff', explanation=explanation, window=window_key,
    )


class Blackcliff(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_defeat_stack(context, request, skill, result, hit_context)

    def on_enemy_defeat(self, context, request):
        source = f'weapon:{context.weapon.key}'
        request.equipment_inputs.setdefault(context.character.id, {})[source] = BlackcliffInputs(enemy_defeated=True)
        from types import SimpleNamespace
        return trigger_defeat_stack(context, request, None, None, SimpleNamespace(hit=True))
