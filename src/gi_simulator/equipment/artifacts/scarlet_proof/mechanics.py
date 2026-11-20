"""血红之证：触发星扩散后十秒的暴击率与星扩散增伤；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import trace_scope
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, KEY, CRIT_RATE, STELLAR_SWIRL_BONUS, WINDOW_DURATION, WINDOW_KEY
from .models import ScarletProofState


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        return []
    buff = Buff(name='血红之证·星扩散后', crit_rate=CRIT_RATE, reaction_modifiers=[
        ReactionModifier(name='血红之证·星扩散', reactions={Reaction.STELLAR_SWIRL}, damage_bonus=STELLAR_SWIRL_BONUS)])
    return [collected(buff, SOURCE, 'window', owner_id=context.character.id)]


def open_window(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.source_id != identity or event.reaction != Reaction.STELLAR_SWIRL:
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, duration=WINDOW_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, ScarletProofState(active=True))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)])


def expire_scarlet_proof(request, source_id, *, explanation=None):
    """显式接口：十秒窗口结束；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Scarlet Proof expiry requires a four-piece holder')
        updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE).active = False
        explain(SOURCE, 'expiry', owner_id=source_id)
        return updated


class ScarletProof(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现星扩散后的窗口。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return open_window(context, request, event)
