"""炽烈的炎之魔女：四件套反应加成与战技叠层；二件套由 ARTIFACT_RULES 收集。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import (SOURCE, KEY, PYRO_BONUS, TRANSFORMATIVE_BONUS, AMPLIFYING_BONUS, STACK_RATIO,
                         STACK_DURATION, MAX_STACKS, STACKS_KEY)

TRANSFORMATIVE = {Reaction.OVERLOADED, Reaction.BURNING, Reaction.BURGEON}


def four_pieces(context):
    return context.artifacts is not None and context.artifacts.sets.get(KEY, 0) >= 4


def collect_passive_buffs(context):
    if not four_pieces(context):
        return []
    owner = context.character.id
    buffs = [collected(Buff(name='炽烈的炎之魔女·反应', reaction_bonus=AMPLIFYING_BONUS, reaction_modifiers=[
        ReactionModifier(name='炽烈的炎之魔女·超载燃烧烈绽放', reactions=set(TRANSFORMATIVE),
                         damage_bonus=TRANSFORMATIVE_BONUS)]), SOURCE, 'reactions', owner_id=owner)]
    stacks = context.state.effect(SOURCE).stacks
    if stacks:
        bonus = PYRO_BONUS * STACK_RATIO / 100 * stacks
        buffs.append(collected(Buff(name=f'炽烈的炎之魔女·{stacks}层', elemental_damage_bonus={Element.PYRO: bonus}),
                               SOURCE, 'stacks', owner_id=owner))
    return buffs


def gain_stack(context, request):
    identity = context.character.id
    if (not four_pieces(context) or cast_kind(request) != 'skill' or request.followup is not None
            or request.party[request.active_index].character.id != identity):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1)})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION)])


def expire_in_place(state, key):
    if key != STACKS_KEY:
        raise ValueError(f'Unknown Crimson Witch window: {key}')
    state.stacks = 0


def expire_crimson_witch(request, source_id, *, explanation=None):
    """显式接口：十秒内没有再次施放战技，清除层数；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.equipment.models import EquipmentState
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Crimson Witch expiry requires a four-piece holder')
        expire_in_place(updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE), STACKS_KEY)
        explain(SOURCE, 'expiry', owner_id=source_id)
        return updated


class CrimsonWitch(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集；四件套反应加成与叠层在这里实现。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return gain_stack(context, request)
