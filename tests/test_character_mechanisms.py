"""Character rule explanations describe evaluated conditions and concrete buffs."""
import importlib

from gi_simulator.models.trace import TraceCollector, trace_scope, buff_source
from gi_simulator.skills.furina.models import FurinaState
from gi_simulator.skills.furina import mechanics as furina


def test_character_mechanism_catalog_resolves_implementations():
    for key in ('escoffier', 'furina', 'skirk', 'vodyanitsa'):
        definition = importlib.import_module(f'gi_simulator.skills.{key}.definition')
        assert definition.MECHANISMS
        identifiers = set()
        for rule in definition.MECHANISMS:
            assert rule['id'].startswith(f'character:{key}.')
            assert rule['id'] not in identifiers
            identifiers.add(rule['id'])
            assert all(rule[field] for field in ('name', 'phase', 'condition', 'effect'))
            module, name = rule['implementation'].split(':')
            assert callable(getattr(importlib.import_module(module), name))


def test_false_c6_guard_is_skipped_and_does_not_spend_use():
    state = FurinaState()
    collector = TraceCollector('full')
    with trace_scope(collector):
        assert furina.c6_after_hit(None, state, 'normal_attack_1') is False
    assert state.c6_remaining == 0
    assert len(collector.entries) == 1
    entry = collector.entries[0]
    assert entry.status == 'skipped'
    assert entry.source == 'character:furina'
    assert entry.mechanism_id == 'character:furina.c6_consume'
    # Normal explanation mode suppresses rejected conditions.
    collector = TraceCollector()
    with trace_scope(collector):
        furina.c6_after_hit(None, state, 'normal_attack_1')
    assert collector.entries == []


def test_constellation_effect_and_buff_have_declared_sources():
    from gi_simulator.skills.skirk.mechanics import c2_on_extinction
    from gi_simulator.skills.skirk.models import SkirkState
    from gi_simulator.skills.skirk.buffs import extinction_attack_bonus
    state = SkirkState(stance='flash', subtlety=45)
    collector = TraceCollector('full')
    events = []
    with trace_scope(collector):
        c2_on_extinction(state, None, 2, event=lambda *a, **kw: events.append((a, kw)))
        buff = extinction_attack_bonus()
        assert buff.attack_percent == .7
        assert buff_source(buff) == ('character:skirk', 'character:skirk.c2_attack')
    assert state.c2_active
    assert events
    assert collector.entries[0].mechanism_id == 'character:skirk.c2_extinction'
    assert collector.entries[0].status == 'triggered'


def test_expiry_is_explained_without_mutating_the_carried_state():
    from gi_simulator import (ActionRequest, PartyMember, load_character, initialize_health,
                             calculate_action, apply_action_result, expire_furina)
    from gi_simulator.skills.furina import actions as actions
    request = initialize_health(ActionRequest(action=actions.cast_burst(), party=[
        PartyMember(character=load_character('furina'))]))
    carried = apply_action_result(request, calculate_action(request))
    collector = TraceCollector('full')
    expired = expire_furina(carried, 'burst', explanation=collector)
    assert carried.character_states[furina.ID].burst_active
    assert not expired.character_states[furina.ID].burst_active
    entries = collector.select(mechanism_id='character:furina.window_expire')
    assert len(entries) == 1 and entries[0].phase == 'expiry'
    assert entries[0].details['window'] == 'burst'


def test_character_buff_reads_keep_owner_without_retriggering_mechanisms():
    from gi_simulator.models.trace import buff_owner
    from gi_simulator.skills.furina.buffs import fanfare_bonus
    collector = TraceCollector('full')
    with trace_scope(collector):
        first = fanfare_bonus(100, .0025, .001)
        second = fanfare_bonus(100, .0025, .001)
        assert first is not second
        assert buff_owner(first) == furina.ID == buff_owner(second)
        assert buff_source(first) == ('character:furina', 'character:furina.fanfare')
    assert not collector.select(kind='character_mechanism')


def test_c4_first_failed_condition_does_not_require_irrelevant_energy_input():
    collector = TraceCollector('full')
    with trace_scope(collector):
        # No request/energy is needed while C4 itself is locked.
        furina.restore_c4_energy(None, None, 0)
    entries = collector.select(mechanism_id='character:furina.c4_energy')
    assert len(entries) == 1 and entries[0].status == 'skipped'
    assert entries[0].message == '未解锁四命'
