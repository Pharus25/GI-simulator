"""焚曜千阳：在场施放战技或爆发获得焚光，元素普攻 / 重击延长持续时间；返回描述，不修改调用方状态。

延长在按帧战斗中追加到现有到期时间（StateEvent ``extend``）。夜魂加持期间装备者在后台时焚光暂停计时，由按帧适配器每 18 帧延长 18 帧实现（gcsim 同）。
"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.skills.runtime import collect_party_values
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, DURATION, INTERVAL, EXTEND, EXTEND_INTERVAL, MAX_EXTENSIONS, NIGHTSOUL_MULTIPLIER)

BUFF_KEY = 'athousandblazingsuns.brilliance'
ICD_KEY = 'athousandblazingsuns.icd'
EXTEND_KEY = 'athousandblazingsuns.extend_icd'


def in_blessing(request, identity):
    return any(s.key == 'nightsoul_blessing' and s.active and s.target_id == identity
               for s in collect_party_values(request, 'statuses'))


def buffs(context, request):
    if not context.state.effect(SOURCE).active:
        return []
    meta, _, _, (crit_damage, attack) = resolve_weapon_properties(context.weapon)
    scale = NIGHTSOUL_MULTIPLIER if in_blessing(request, context.character.id) else 1
    return [collected(Buff(name=f'{meta["name"]}·焚光', crit_damage=crit_damage * scale, attack_percent=attack * scale),
                      SOURCE, 'brilliance', owner_id=context.character.id)]


def start(context, request):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (cast_kind(request) not in ('skill', 'burst') or request.followup is not None or not state.ready
            or request.party[request.caster_index].character.id != identity
            or request.party[request.active_index].character.id != identity):
        return EquipmentEffects()
    explain(SOURCE, 'brilliance', owner_id=identity, duration=DURATION)
    new = state.model_copy(update={'active': True, 'extensions': 0, 'ready': False})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=DURATION),
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])


def extend(context, request, skill, result, hit_context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (not hit_context.hit or skill.damage_type not in ('normal', 'charged') or skill.element == Element.NONE
            or not state.active or state.extensions >= MAX_EXTENSIONS or not state.extend_ready
            or request.party[request.active_index].character.id != identity):
        return EquipmentEffects()
    new = state.model_copy(update={'extensions': state.extensions + 1, 'extend_ready': False})
    explain(SOURCE, 'extend', owner_id=identity, extensions=new.extensions)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=BUFF_KEY, operation='extend', duration=EXTEND),
        StateEvent(source_id=identity, key=EXTEND_KEY, operation='refresh', duration=EXTEND_INTERVAL)])


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active, state.extensions = False, 0
    elif key == ICD_KEY:
        state.ready = True
    elif key == EXTEND_KEY:
        state.extend_ready = True
    else:
        raise ValueError(f'Unknown A Thousand Blazing Suns window: {key}')


class AThousandBlazingSuns(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return buffs(context, request)

    def on_cast(self, context, request):
        return start(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return extend(context, request, skill, result, hit_context)
