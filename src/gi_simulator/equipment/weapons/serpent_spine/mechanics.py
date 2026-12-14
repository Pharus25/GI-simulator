"""螭骨剑：在场每 4 秒叠层增伤与易伤，在场受击扣血减少 1 层（1 秒限频）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    KEY,
    LOSS_ICD_KEY,
    LOSS_ICD_SECONDS,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
)


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (dmg_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}', damage_bonus=dmg_bonus * stacks),
        SOURCE, 'stack', owner_id=context.character.id,
    )]


def incoming_damage_factor(context):
    """按本地文本每层提高受到的伤害（gcsim 未实现此效果）；本次受击用减层前层数。"""
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return 1
    _, _, _, (_, incoming_per_stack) = resolve_weapon_properties(context.weapon)
    return 1 + stacks * incoming_per_stack / 100


def observe_damage_taken(context, request, events):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'loss', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not any(e.reason == 'damage' and e.target_id == identity and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.loss_ready:
        observe(SOURCE, 'loss', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new_stacks = max(0, state.stacks - 1)
    new_state = state.model_copy(update={'stacks': new_stacks, 'loss_ready': False})
    explain(SOURCE, 'loss', owner_id=identity, stacks=new_stacks, duration=LOSS_ICD_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=LOSS_ICD_KEY, operation='refresh', duration=LOSS_ICD_SECONDS)],
    )


def add_stack_in_place(state):
    if state.stacks < MAX_STACKS:
        state.stacks += 1


def expire_in_place(state, key):
    if key != LOSS_ICD_KEY:
        raise ValueError(f'Unknown Serpent Spine window: {key}')
    state.loss_ready = True


def add_serpent_spine_stack(request, source_id, *, explanation=None):
    """显式接口：等同在场 4 秒，叠加 1 层破浪（至多 5 层）；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, add_stack_in_place,
        label='Serpent Spine', explanation=explanation, window='stack',
    )


def expire_serpent_spine_icd(request, source_id, *, explanation=None):
    """显式接口：1 秒受击减层限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, LOSS_ICD_KEY),
        label='Serpent Spine', explanation=explanation, window='loss_icd',
    )


class SerpentSpine(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def incoming_damage_multiplier(self, context, request):
        return incoming_damage_factor(context)

    def on_health_events(self, context, request, events):
        return observe_damage_taken(context, request, events)
