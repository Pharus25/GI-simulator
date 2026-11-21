"""乐园遗落之花：绽放类反应增伤与叠层；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, BLOOM_BONUS, LUNAR_BONUS, STACK_RATIO, STACK_DURATION, MAX_STACKS, INTERVAL

BLOOMS = frozenset({Reaction.BLOOM, Reaction.HYPERBLOOM, Reaction.BURGEON})
TRIGGERS = BLOOMS | {Reaction.LUNAR_BLOOM}
STACK_KEY = 'flowerofparadiselost.stacks'
ICD_KEY = 'flowerofparadiselost.icd'


def collect_buffs(context):
    scale = 1 + context.state.effect(SOURCE).stacks * STACK_RATIO / 100
    return [collected(Buff(name='乐园遗落之花', reaction_modifiers=[
        ReactionModifier(name='乐园遗落之花·绽放', reactions=set(BLOOMS), damage_bonus=BLOOM_BONUS * scale),
        ReactionModifier(name='乐园遗落之花·月绽放', reactions={Reaction.LUNAR_BLOOM}, damage_bonus=LUNAR_BONUS * scale)]),
        SOURCE, 'bonus', owner_id=context.character.id)]


def gain_stack(context, request, event):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (not isinstance(event, ReactionEvent) or event.reaction not in TRIGGERS or event.source_id != identity
            or not state.ready):
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=STACK_DURATION),
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Flower of Paradise Lost window: {key}')


class FlowerOfParadiseLost(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_event(self, context, request, event):
        return gain_stack(context, request, event)
