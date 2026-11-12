"""Explanations share real execution and preserve explicit operation boundaries."""
from enka.enums.gi import Element
from gi_simulator import (ActionRequest, PartyMember, Buff, Skill, SimulationRequest,
    calculate_action, calculate_damage, apply_action_result, switch_active_member)
from gi_simulator.engine.action_log import (
    TraceCollector, emit_trace, trace_scope, register_buff_source, copy_buff_source,
)
from enka_helpers import make_character


def request(*, hit=True):
    character = make_character(element=Element.PYRO)
    return ActionRequest(action=Skill(name='test hit', multiplier=1, element=Element.PYRO),
                         party=[PartyMember(character=character)], hit=hit)


def test_default_action_records_real_damage_without_changing_input():
    req = request()
    before = req.model_copy(deep=True)
    result = calculate_action(req)
    assert any(e.kind == 'damage_resolved' and e.hit_index == 0 for e in result.trace)
    assert req == before
    assert result.damages == calculate_action(req).damages


def test_shared_collector_keeps_order_but_result_contains_only_current_action():
    collector = TraceCollector()
    first = calculate_action(request(), explanation=collector)
    second = calculate_action(request(), explanation=collector)
    assert collector.entries == first.trace + second.trace
    assert second.trace[0].sequence == len(first.trace)
    apply_action_result(request(), first, explanation=collector)
    assert collector.entries[-1].kind == 'state_carried'
    updated, events = switch_active_member(request(), 0, explanation=collector)
    assert updated.active_index == 0 and events == []
    assert first.trace[-1].sequence < second.trace[0].sequence


def test_full_mode_explains_missed_hit_without_running_damage():
    result = calculate_action(request(hit=False), explanation=TraceCollector('full'))
    assert result.damages == []
    missed = [e for e in result.trace if e.kind == 'hit_skipped']
    assert len(missed) == 1 and missed[0].hit_index == 0
    assert 'no hit' in missed[0].details['reason']
    assert not any(e.kind == 'hit_skipped' for e in calculate_action(request(hit=False)).trace)


def test_buff_provenance_uses_identity_not_name_and_survives_explicit_copy():
    req = request()
    one, two = Buff(name='same', flat_attack=10), Buff(name='same', flat_attack=20)
    collector = TraceCollector()
    with trace_scope(collector):
        register_buff_source(one, 'weapon:first', 'first.passive', owner_id=11)
        two = copy_buff_source(one, two)
        register_buff_source(two, 'artifact:second', 'second.passive', owner_id=22)
        simulation = SimulationRequest(character=req.party[0].character, skill=req.action, buffs=[one, two])
        assert simulation.buffs[0] is one
        calculate_damage(simulation)
    used = [e for e in collector.entries if e.kind == 'buff_used']
    assert [(e.source, e.mechanism_id, e.details['owner_id']) for e in used] == [
        ('weapon:first', 'first.passive', 11), ('artifact:second', 'second.passive', 22)]


def test_trace_scope_restores_context_on_error_and_explicitly_clears_hit_index():
    collector = TraceCollector('full')
    with trace_scope(collector, phase='damage', hit_index=3):
        with trace_scope(phase='healing', hit_index=None):
            emit_trace('check', status='info')
        try:
            with trace_scope(phase='failed', hit_index=9):
                raise ValueError('test')
        except ValueError:
            pass
        emit_trace('after', status='info')
    emit_trace('outside')
    assert [(e.phase, e.hit_index) for e in collector.entries] == [('healing', None), ('damage', 3)]


def test_modes_preserve_numerical_result_and_damage_filters():
    req = request()
    req.party[0].buffs.append(Buff(name='snapshot only', healing_bonus=1))
    normal = calculate_action(req)
    full = calculate_action(req, explanation=TraceCollector('full'))
    assert normal.damages == full.damages
    assert normal.healings == full.healings
    assert any(e.kind == 'buff_read' and e.details.get('buff_name') == 'snapshot only' for e in full.trace)
    assert not any(e.kind == 'buff_used' and e.details.get('buff_name') == 'snapshot only' for e in full.trace)


def test_persistent_origin_survives_copy_and_apply():
    from gi_simulator.models.actions import AppliedEffect
    from gi_simulator.models.trace import BuffOrigin
    from gi_simulator.engine.effects import apply_effects
    req = request()
    effect = AppliedEffect(source_id=req.party[0].character.id, effect_id='test',
        target='member', target_index=0, buff=Buff(name='persist', flat_attack=10),
        origin=BuffOrigin(source='character:test', mechanism_id='test.passive', owner_id=req.party[0].character.id))
    effect = AppliedEffect.model_validate(effect.model_dump(mode='json'))
    updated = apply_effects(req, [effect.model_copy(deep=True)])
    result = calculate_action(updated.model_copy(deep=True))
    used = [e for e in result.trace if e.kind == 'buff_used' and e.source == 'character:test']
    assert len(used) == 1 and used[0].mechanism_id == 'test.passive'
    assert req.party[0].buffs == []


def test_same_member_switch_does_not_claim_switch_trigger():
    collector = TraceCollector('full')
    switch_active_member(request(), 0, explanation=collector)
    assert not collector.select(kind='active_member_switched')
    assert collector.select(kind='active_member_unchanged')


def test_filtered_damage_type_is_never_claimed_used():
    req = request()
    req.action.damage_type = 'normal'
    req.party[0].buffs.append(Buff(name='burst only', damage_types=['burst'], flat_attack=100))
    baseline = calculate_action(request()).damages
    result = calculate_action(req, explanation=TraceCollector('full'))
    assert result.damages == baseline
    assert any(e.kind == 'buff_filtered' and e.details.get('buff_name') == 'burst only' for e in result.trace)
    assert not any(e.kind == 'buff_used' and e.details.get('buff_name') == 'burst only' for e in result.trace)


def test_apply_effects_does_not_fill_origin_on_caller_owned_effect():
    from gi_simulator.models.actions import AppliedEffect
    from gi_simulator.engine.effects import apply_effects
    req = request()
    effect = AppliedEffect(source_id=req.party[0].character.id, effect_id='external',
        target='member', target_index=0, buff=Buff(name='external', flat_attack=10))
    before = effect.model_copy(deep=True)
    collector = TraceCollector()
    with trace_scope(collector):
        register_buff_source(effect.buff, 'weapon:test', 'weapon:test.passive')
        updated = apply_effects(req, [effect])
    assert effect == before
    assert effect.origin is None
    assert updated.party[0].buffs[0].origin.source == 'weapon:test'


def test_explanation_keyword_and_calculation_traces_are_discoverable():
    from inspect import Parameter, signature
    from gi_simulator.engine.healing import calculate_healing
    for function in (calculate_action, calculate_damage, calculate_healing):
        parameter = signature(function).parameters['explanation']
        assert parameter.kind == Parameter.KEYWORD_ONLY
        assert parameter.default is None
    assert 'buff_trace' in signature(calculate_damage).parameters
    assert 'trace' in signature(calculate_healing).parameters


def test_readable_timeline_distinguishes_usage_and_snapshot_without_losing_data():
    from gi_simulator import TraceEntry, format_trace
    entry = TraceEntry(kind='buff_used', source='weapon:example', phase='calculate_damage',
        hit_index=0, details={'buff_name': '攻击增益', 'used_fields': ['attack_percent'],
                            'buff': {'name': '攻击增益', 'attack_percent': 0.2, 'crit_rate': 0}})
    short = format_trace([entry])
    assert '伤害结算·第1段' in short and '使用增益：攻击增益' in short
    assert '0.2' in short and 'crit_rate' not in short
    assert 'crit_rate' in format_trace([entry], include_details=True)
    assert entry.details['buff']['crit_rate'] == 0


def test_serialized_timeline_uses_names_without_rewriting_numeric_events():
    from gi_simulator import TraceEntry, ReactionEvent, format_trace
    req = request()
    req.party[0].character.name = '施法者'
    teammate = make_character()
    teammate.id, teammate.name = 2, '队友'
    req.party.append(PartyMember(character=teammate))
    req.combat_events = [ReactionEvent(source_id=2, reaction='freeze', elements=['hydro', 'cryo'])]
    result = calculate_action(request=req)
    entries = [TraceEntry.model_validate_json(entry.model_dump_json()) for entry in result.trace]
    before = [entry.model_dump() for entry in entries]
    event = next(entry for entry in entries if entry.kind == 'combat_event')
    assert event.source == '2' and event.details['event']['source_id'] == 2
    for include_details in (False, True):
        text = format_trace(entries, include_details=include_details)
        assert '执行 施法者：伤害结算完成' in text
        assert '执行 队友：combat_event' in text
        assert '"来源": "队友"' in text
        assert 'display_names' not in text and 'source_id' not in text
    assert [entry.model_dump() for entry in entries] == before


def test_shared_collector_keeps_names_for_each_operation():
    collector = TraceCollector()
    req = request()
    req.party[0].character.name = '第一次角色名'
    calculate_action(req, explanation=collector)
    req.party[0].character.name = '第二次角色名'
    calculate_action(req, explanation=collector)
    text = collector.format()
    assert '执行 第一次角色名：伤害结算完成' in text
    assert '执行 第二次角色名：伤害结算完成' in text


def test_nested_display_preserves_events_and_needs_no_assets(monkeypatch):
    from types import SimpleNamespace
    from pathlib import Path
    from gi_simulator import HealthEvent

    def unexpected_read(*args, **kwargs):
        raise AssertionError('Display formatting must use existing characters')

    monkeypatch.setattr(Path, 'read_text', unexpected_read)
    context = SimpleNamespace(party=[
        SimpleNamespace(character=SimpleNamespace(id=10000140, name='沃雅妮莎')),
        SimpleNamespace(character=SimpleNamespace(id=10000015, name='凯亚')),
    ])
    collector = TraceCollector(context=context)
    event = HealthEvent(source_id=10000140, target_id=10000015, reason='healing',
        before=0, after=10000015, maximum=10000015, theoretical=10000015, effective=10000015)
    before = event.model_dump()
    displayed = collector.display({'event': event, 'target': 'member', 'target_index': 1})
    assert displayed['目标'] == '凯亚'
    assert displayed['event']['来源'] == '沃雅妮莎'
    assert displayed['event']['目标'] == '凯亚'
    assert displayed['event']['effective'] == 10000015
    assert event.model_dump() == before
    assert '凯亚' in collector.format_value([event])
    assert collector.name(99999999) == '未知角色(99999999)'
