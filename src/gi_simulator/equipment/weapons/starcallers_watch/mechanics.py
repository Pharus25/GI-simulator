"""祭星者之望：常驻元素精通与照夜之镜；返回描述，不修改调用方状态。

单目标：视为敌人始终在附近。护盾不模拟承伤，只以护盾事件（``ShieldEvent``）作为创造护盾的依据。
"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, MIRROR_NAME, MIRROR_DURATION, MIRROR_INTERVAL

MIRROR_KEY = 'starcaller.mirror'
ICD_KEY = 'starcaller.icd'


def collect_passive_buffs(context):
    meta, _, _, (mastery, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], elemental_mastery=mastery), SOURCE, 'mastery',
                      owner_id=context.character.id)]


def party_mirror_buffs(context, request, index):
    if not context.state.effect(SOURCE).mirror_active or index != request.active_index:
        return []
    meta, _, _, (_, bonus) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{MIRROR_NAME}', damage_bonus=bonus), SOURCE, 'mirror_bonus',
                      owner_id=context.character.id)]


def activate_mirror(context, request, event):
    identity = context.character.id
    if not isinstance(event, ShieldEvent) or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'mirror', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'mirror_active': True, 'ready': False})
    explain(SOURCE, 'mirror', owner_id=identity, state_after=new.model_dump(), duration=MIRROR_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=MIRROR_KEY, operation='refresh', duration=MIRROR_DURATION),
                      StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=MIRROR_INTERVAL)])


def expire_in_place(state, key):
    if key == MIRROR_KEY:
        state.mirror_active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f"Unknown Starcaller's Watch window: {key}")


def expire_starcaller(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'mirror'（效果结束）或 'icd'（限频恢复）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError("Starcaller's Watch expiry requires its equipped holder")
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'mirror': MIRROR_KEY, 'icd': ICD_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class StarcallersWatch(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_mirror_buffs(context, request, index)

    def on_event(self, context, request, event):
        return activate_mirror(context, request, event)
