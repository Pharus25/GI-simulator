"""饰金之梦：触发反应后按队友元素构成获得强化；二件套由 ARTIFACT_RULES 收集。

强化的 8 秒持续时间与 8 秒限频同时开始（gcsim 同），故用同一状态表示。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, ATTACK_PER_SAME, MASTERY_PER_OTHER, MAX_COUNT, DURATION

WINDOW_KEY = 'gildeddreams.window'


def collect_buffs(context, request):
    if not context.state.effect(SOURCE).active:
        return []
    holder = context.character
    others = [m.character for m in request.party if m.character.id != holder.id]
    same = min(MAX_COUNT, sum(c.element == holder.element for c in others))
    different = min(MAX_COUNT, len(others) - sum(c.element == holder.element for c in others))
    return [collected(Buff(name='饰金之梦', attack_percent=ATTACK_PER_SAME * same,
                           elemental_mastery=MASTERY_PER_OTHER * different), SOURCE, 'window', owner_id=holder.id)]


def on_reaction(context, request, event):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    # gcsim 订阅全部反应事件，燃烧只在开始时发出 OnBurning。
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity or state.active:
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, duration=DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
                            state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh',
                                                     duration=DURATION)])


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Gilded Dreams window: {key}')
    state.active = False


class GildedDreams(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_buffs(context, request)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
