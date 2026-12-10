"""白湖冬羽：被动规则与引擎阶段编排；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ENERGY_ICD_KEY,
    ENERGY_INTERVAL,
    ENERGY_REQUIRES_MAX_STACKS,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACK_DURATION,
    STACK_ICD_KEY,
    STACK_INTERVAL,
    STACK_NAME,
    STACK_PREFIX,
)

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def slot_key(slot):
    return f'{STACK_PREFIX}{slot}'


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    stacks = sum(state.slots)
    if not stacks:
        return []
    meta, _, _, (attack_percent, stellar_crit_damage, _) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [
        collected(
            Buff(name=f'{meta["name"]}·{STACK_NAME}×{stacks}', attack_percent=attack_percent * stacks),
            SOURCE,
            'stack',
            owner_id=identity,
        )
    ]
    if stacks == MAX_STACKS:
        name = f'{meta["name"]}·{PASSIVE_NAME}'
        origin = effect_origin(SOURCE, 'stellar_crit_damage', identity)
        buffs.append(
            collected(
                Buff(
                    name=name,
                    reaction_modifiers=[
                        ReactionModifier(
                            name=name,
                            origin=origin,
                            reactions=set(STELLAR_REACTIONS),
                            crit_damage=stellar_crit_damage,
                        )
                    ],
                ),
                SOURCE,
                'stellar_crit_damage',
                owner_id=identity,
            )
        )
    return buffs


def gain_stack(context, request, skill, result, hit_context):
    """装备者元素战技命中敌人时（含后台）获得一层独立计时的「湖色的哀告」，0.1 秒限频。"""
    if skill.damage_type != 'skill' or not hit_context.hit:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.stack_ready:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    slots, slot = list(state.slots), state.next_slot
    slots[slot] = True
    next_slot = (slot + 1) % MAX_STACKS
    new = state.model_copy(update={'slots': slots, 'next_slot': next_slot, 'stack_ready': False})
    explain(SOURCE, 'stack', owner_id=identity, slot=slot, stacks=sum(slots), duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=slot_key(slot), operation='refresh', duration=STACK_DURATION),
            StateEvent(source_id=identity, key=STACK_ICD_KEY, operation='refresh', duration=STACK_INTERVAL),
        ],
    )


def refund_energy(context, trigger):
    """持有 3 层时触发星烁反应或造成星烁反应伤害，为装备者恢复元素能量（3.5 秒限频）。"""
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if ENERGY_REQUIRES_MAX_STACKS and sum(state.slots) < MAX_STACKS:
        explain(SOURCE, 'energy', owner_id=identity, triggered=False, reason='insufficient_stacks', trigger=trigger)
        return EquipmentEffects()
    if not state.energy_ready:
        explain(SOURCE, 'energy', owner_id=identity, triggered=False, reason='cooldown_not_ready', trigger=trigger)
        return EquipmentEffects()
    meta, _, _, (_, _, energy_amount) = resolve_weapon_properties(context.weapon)
    new = state.model_copy(update={'energy_ready': False})
    explain(SOURCE, 'energy', owner_id=identity, amount=energy_amount, trigger=trigger)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        energy_events=[
            EnergyEvent(
                kind='direct_energy',
                source_id=identity,
                target_id=identity,
                amount=energy_amount,
                reason=f'{meta["name"]}·{PASSIVE_NAME}',
            )
        ],
        state_events=[
            StateEvent(source_id=identity, key=ENERGY_ICD_KEY, operation='refresh', duration=ENERGY_INTERVAL),
        ],
    )


def expire_in_place(state, key):
    if key == STACK_ICD_KEY:
        state.stack_ready = True
    elif key == ENERGY_ICD_KEY:
        state.energy_ready = True
    elif key.startswith(STACK_PREFIX):
        slots = list(state.slots)
        slots[int(key.removeprefix(STACK_PREFIX))] = False
        state.slots = slots
    else:
        raise ValueError(f'Unknown Whitelake Frostfeather window: {key}')


def expire_whitelake(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'stack0'/'stack1'/'stack2'、'stack_icd' 或 'energy_icd'；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Whitelake Frostfeather', explanation=explanation, window=window,
    )


class WhitelakeFrostfeather(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)

    def on_event(self, context, request, event):
        if (isinstance(event, ReactionEvent) and event.reaction in STELLAR_REACTIONS
                and event.source_id == context.character.id):
            return refund_energy(context, event.reaction.value)
        return EquipmentEffects()

    def on_reaction_damage(self, context, request, event):
        breakdown = event.result.breakdown
        if event.source_id == context.character.id and breakdown.reaction in STELLAR_REACTIONS:
            return refund_energy(context, f'{breakdown.reaction.value}_damage')
        return EquipmentEffects()
