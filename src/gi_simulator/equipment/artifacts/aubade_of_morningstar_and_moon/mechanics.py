"""晨星与月的晓歌：后台月曜增伤与登场 3 秒宽限；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from gi_simulator.skills.lunar import moonsign_level
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain
from .definition import SOURCE, KEY, OFF_FIELD_BONUS, GLEAM_BONUS, ON_FIELD_GRACE

GRACE_KEY = 'aubade.grace'
LUNAR = frozenset({Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE})


def lunar_modifiers(context, request, damage):
    identity = context.character.id
    if damage.reaction not in LUNAR or identity not in {c.source_id for c in damage.contributors}:
        return {}
    holder = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if holder == request.active_index and not context.state.effect(SOURCE).grace:
        explain(SOURCE, 'lunar', owner_id=identity, triggered=False, reason='on_field')
        return {}
    bonus = OFF_FIELD_BONUS + (GLEAM_BONUS if moonsign_level(request) >= 2 else 0)
    return {identity: [ReactionModifier(name='晨星与月的晓歌', reactions=set(LUNAR), damage_bonus=bonus)]}


def on_switch(context, *, entering):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if entering:
        new = state.model_copy(update={'grace': True})
        event = StateEvent(source_id=identity, key=GRACE_KEY, operation='refresh', duration=ON_FIELD_GRACE)
    else:
        new = state.model_copy(update={'grace': False})
        event = StateEvent(source_id=identity, key=GRACE_KEY, operation='clear')
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[event])


def expire_in_place(state, key):
    if key != GRACE_KEY:
        raise ValueError(f'Unknown Aubade window: {key}')
    state.grace = False


def expire_aubade(request, source_id, *, explanation=None):
    """显式接口：装备者登场满 3 秒，移除宽限；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None:
            raise ValueError('Aubade expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, GRACE_KEY)
        return updated


class AubadeOfMorningstarAndMoon(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def prepare_reaction_damage(self, context, request, damage):
        return lunar_modifiers(context, request, damage)

    def on_switch(self, context, *, entering):
        return on_switch(context, entering=entering)
