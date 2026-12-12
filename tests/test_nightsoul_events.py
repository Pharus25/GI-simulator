"""夜魂值事件：产生 / 消耗夜魂值时发出 NightsoulGenerateEvent / NightsoulConsumeEvent（gcsim 夜魂模板同）。"""
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import NightsoulConsumeEvent, NightsoulGenerateEvent
from gi_simulator.skills.nightsoul import consumed, generated
from gi_simulator.skills.varesa.mechanics import ID as VARESA, consume_all_nightsoul, gain_nightsoul
from gi_simulator.skills.varesa.models import VaresaState


def test_helpers_clamp_negative_amounts_to_zero():
    effects = ActionEffects()
    generated(effects, VARESA, -1)
    consumed(effects, VARESA, 3)
    assert effects.emitted_events == [NightsoulGenerateEvent(source_id=VARESA, amount=0),
                                      NightsoulConsumeEvent(source_id=VARESA, amount=3)]


def test_generation_at_the_cap_still_emits_an_event():
    state, effects = VaresaState(nightsoul=30), ActionEffects()
    assert gain_nightsoul(state, 25, effects) == 10
    assert gain_nightsoul(state, 25, effects) == 0
    assert [e.amount for e in effects.emitted_events] == [10, 0]


def test_consuming_empty_nightsoul_still_emits_an_event():
    state, effects = VaresaState(nightsoul=0), ActionEffects()
    consume_all_nightsoul(state, effects)
    assert effects.emitted_events == [NightsoulConsumeEvent(source_id=VARESA, amount=0)]
