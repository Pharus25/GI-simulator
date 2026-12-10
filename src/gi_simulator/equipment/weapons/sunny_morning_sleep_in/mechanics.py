"""寝正月初晴：扩散、战技命中、爆发命中各自的元素精通提升；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, SWIRL_REACTIONS, WINDOWS

LABELS = {'swirl': '扩散', 'skill': '元素战技', 'burst': '元素爆发'}


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, values = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{LABELS[name]}', elemental_mastery=value), SOURCE, name,
                      owner_id=context.character.id)
            for name, value in zip(WINDOWS, values) if getattr(state, name)]


def activate(context, name, **details):
    identity = context.character.id
    if context.off_field:
        explain(SOURCE, name, owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    key, duration = WINDOWS[name]
    explain(SOURCE, name, owner_id=identity, duration=duration, **details)
    state = context.state.effect(SOURCE).model_copy(update={name: True})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state)],
                            state_events=[StateEvent(source_id=identity, key=key, operation='refresh', duration=duration)])


def on_swirl(context, request, event):
    if (not isinstance(event, ReactionEvent) or event.source_id != context.character.id
            or event.reaction.value not in SWIRL_REACTIONS):
        return EquipmentEffects()
    return activate(context, 'swirl', reaction=event.reaction.value)


def on_hit(context, request, skill, result, hit_context):
    if skill.damage_type not in ('skill', 'burst') or not hit_context.hit:
        return EquipmentEffects()
    return activate(context, skill.damage_type)


def expire_in_place(state, key):
    name = next((n for n, (k, _) in WINDOWS.items() if k == key), None)
    if name is None:
        raise ValueError(f'Unknown Sunny Morning Sleep-In window: {key}')
    setattr(state, name, False)


def expire_sunny_morning(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'swirl'、'skill' 或 'burst'；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Sunny Morning Sleep-In expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, WINDOWS[window][0] if window in WINDOWS else window)
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class SunnyMorningSleepIn(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_swirl(context, request, event)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_hit(context, request, skill, result, hit_context)
