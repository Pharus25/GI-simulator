"""黑曜秘典：夜魂加持在场增伤；在场消耗夜魂值后暴击率提升（NightsoulConsumeEvent，gcsim 同）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import NightsoulConsumeEvent, StateEvent
from gi_simulator.skills.runtime import collect_party_values
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, KEY, DAMAGE_BONUS, CRIT_RATE, DURATION, INTERVAL

CRIT_KEY = 'obsidiancodex.crit'
ICD_KEY = 'obsidiancodex.icd'


def four_pieces(context):
    return context.artifacts is not None and context.artifacts.sets.get(KEY, 0) >= 4


def collect(context, request):
    identity = context.character.id
    result = []
    blessing = any(s.key == 'nightsoul_blessing' and s.active and s.target_id == identity
                   for s in collect_party_values(request, 'statuses'))
    if blessing and request.party[request.active_index].character.id == identity:
        result.append(collected(Buff(name='黑曜秘典·2件套', damage_bonus=DAMAGE_BONUS), SOURCE, 'blessing',
                                owner_id=identity))
    if four_pieces(context) and context.state.effect(SOURCE).crit:
        result.append(collected(Buff(name='黑曜秘典·4件套', crit_rate=CRIT_RATE), SOURCE, 'crit', owner_id=identity))
    return result


def on_consume(context, request, event):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (not four_pieces(context) or not isinstance(event, NightsoulConsumeEvent) or event.source_id != identity
            or request.party[request.active_index].character.id != identity or not state.ready):
        return EquipmentEffects()
    consumed = state.consumed + event.amount
    if consumed < 1:
        return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'consumed': consumed}))])
    explain(SOURCE, 'crit', owner_id=identity, duration=DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'consumed': 0, 'crit': True, 'ready': False}))],
        state_events=[StateEvent(source_id=identity, key=CRIT_KEY, operation='refresh', duration=DURATION),
                      StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])


def expire_in_place(state, key):
    if key == CRIT_KEY:
        state.crit = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Obsidian Codex window: {key}')


class ObsidianCodex(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect(context, request)

    def on_event(self, context, request, event):
        return on_consume(context, request, event)
