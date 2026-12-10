"""回声之林夜话：施放元素战技后的岩元素伤害加成，结晶护盾 / 月笼时提高 150%；二件套由 ARTIFACT_RULES 收集。

强化条件按 gcsim 的 lastF 判定（见 battle.py）；显式接口在装备者在场获得结晶护盾时直接置为强化。
"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import trace_scope
from gi_simulator.models import Buff
from gi_simulator.models.events import ShieldEvent, StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .definition import SOURCE, KEY, GEO_BONUS, ENHANCE_RATIO, DURATION, LINGER

WINDOW_KEY = 'nighttimewhispers.window'
ENHANCED_KEY = 'nighttimewhispers.enhanced'


def geo_bonus(enhanced):
    """岩元素伤害加成（百分数）：20，强化时 50。"""
    return GEO_BONUS * (1 + ENHANCE_RATIO / 100) if enhanced else GEO_BONUS


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        observe(SOURCE, 'geo_bonus', owner_id=context.character.id, reason='inactive')
        return []
    name = '回声之林夜话·强化' if state.enhanced else '回声之林夜话'
    return [collected(Buff(name=name, elemental_damage_bonus={'geo': geo_bonus(state.enhanced)}), SOURCE,
                      'geo_bonus', owner_id=context.character.id)]


def _holder_active(context, request):
    return request.party[request.active_index].character.id == context.character.id


def open_window(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None or not _holder_active(context, request):
        explain(SOURCE, 'window', owner_id=identity, triggered=False, reason='not_on_field_skill_cast')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'window', owner_id=identity, duration=DURATION, enhanced=state.enhanced)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION)])


def crystallize_shield(context, request, event):
    """显式接口：装备者在场获得结晶护盾时进入强化（持续时间由调用方以 ``expire_nighttime_whispers`` 结束）。"""
    if not (isinstance(event, ShieldEvent) and event.shield_type == 'crystallize' and _holder_active(context, request)):
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'enhanced', owner_id=identity, reason='crystallize_shield')
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'enhanced': True}))])


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.active = False
    elif key == ENHANCED_KEY:
        state.enhanced = False
    else:
        raise ValueError(f'Unknown Nighttime Whispers window: {key}')


def expire_nighttime_whispers(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'window'（10 秒窗口结束）或 'enhanced'（结晶护盾 / 月笼结束 1 秒后）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Nighttime Whispers expiry requires a four-piece holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, f'nighttimewhispers.{window}')
        explain(SOURCE, 'expiry', owner_id=source_id, window=window)
        return updated


class Nighttimewhispersintheechoingwoods(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)

    def on_event(self, context, request, event):
        return crystallize_shield(context, request, event)
