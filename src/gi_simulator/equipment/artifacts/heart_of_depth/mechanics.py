"""沉沦之心：施放元素战技后的普攻重击增伤窗口；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import trace_scope
from gi_simulator.models import Buff, SkillAction
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .definition import SOURCE, KEY, ATTACK_BONUS, WINDOW_DURATION, WINDOW_KEY
from .models import HeartOfDepthState


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        observe(SOURCE, 'attack_bonus', owner_id=context.character.id, reason='inactive')
        return []
    return [collected(Buff(name='沉沦之心·普攻重击', damage_bonus=ATTACK_BONUS, damage_types=['normal', 'charged']),
                      SOURCE, 'attack_bonus', owner_id=context.character.id)]


def open_window(context, request):
    cast = request.cast_type
    if isinstance(request.action, SkillAction):
        cast = 'skill' if request.action.key in ('skill', 'skill_hold') else None
    identity = context.character.id
    if cast != 'skill' or request.followup is not None:
        explain(SOURCE, 'window', owner_id=identity, triggered=False,
                reason='not_skill_cast' if cast != 'skill' else 'followup_action')
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, duration=WINDOW_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, HeartOfDepthState(active=True))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)])


def expire_heart_of_depth(request, source_id, *, explanation=None):
    """显式接口：十五秒窗口结束，返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Heart of Depth expiry requires a four-piece holder')
        updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE).active = False
        explain(SOURCE, 'expiry', owner_id=source_id)
        return updated


class HeartOfDepth(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现战技后的窗口。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)
