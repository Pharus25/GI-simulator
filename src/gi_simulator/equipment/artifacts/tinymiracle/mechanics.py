"""奇迹：二件套全元素抗性；四件套受到元素伤害后提高该元素抗性 10 秒（10 秒一次）。gcsim 未实现该套装。

角色抗性只作用于装备者受到的伤害（``incoming_damage``，元素为 ``incoming_element``）。
"""
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain
from .definition import SOURCE, KEY, ALL_RESISTANCE, HIT_RESISTANCE, DURATION, ELEMENTS, WINDOW_KEY


def _pieces(context):
    return 0 if context.artifacts is None else context.artifacts.sets.get(KEY, 0)


def resistance_bonus(context, request):
    bonus = {element: ALL_RESISTANCE for element in ELEMENTS}
    active = context.state.effect(SOURCE).element
    if active is not None and _pieces(context) >= 4:
        bonus[active] += HIT_RESISTANCE
    return bonus


def on_health_events(context, request, events):
    identity = context.character.id
    element = request.incoming_element
    if _pieces(context) < 4 or element not in ELEMENTS:
        return EquipmentEffects()
    if not any(e.target_id == identity and e.reason == 'damage' and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.element is not None:
        explain(SOURCE, 'hit_resistance', owner_id=identity, triggered=False, reason='cooldown')
        return EquipmentEffects()
    explain(SOURCE, 'hit_resistance', owner_id=identity, element=element, duration=DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'element': element}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='activate', duration=DURATION)])


def expire_in_place(state):
    state.element = None


class TinyMiracle(EquipmentEffect):
    def resistance_bonus(self, context, request):
        return resistance_bonus(context, request)

    def on_health_events(self, context, request, events):
        return on_health_events(context, request, events)
