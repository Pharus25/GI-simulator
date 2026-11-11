"""Equipment rule catalogs and observational ownership stay connected to execution."""

from gi_simulator import (AzurelightState, EquipmentState, artifacts_from_stats,
                         load_character, load_weapon)
from gi_simulator.equipment import collect_buffs
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.trace import TraceCollector, buff_owner, buff_source, trace_scope


def test_equipment_catalog_points_to_named_rules_with_chinese_descriptions():
    for registration in equipment().values():
        # Catalog public loader is the same lazy source used by extension consumers.
        for mechanism in resolve(registration.mechanisms_loader):
            assert callable(resolve(mechanism['implementation']))
            assert any('\u4e00' <= c <= '\u9fff' for c in mechanism['name'])
            assert any('\u4e00' <= c <= '\u9fff' for c in mechanism['condition'])
            assert any('\u4e00' <= c <= '\u9fff' for c in mechanism['effect'])


def test_collect_is_read_only_and_attributes_every_equipment_buff_to_owner():
    character = load_character('kaeya')
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={}, sets={'goldentroupe': 4})
    state = EquipmentState(energy=0, effects={'weapon:azurelight': AzurelightState(active=True)})
    before = state.model_copy(deep=True)
    collector = TraceCollector('full')
    with trace_scope(collector, phase='damage'):
        buffs = collect_buffs(character, weapon=load_weapon('azurelight'), artifacts=artifacts,
                              equipment_state=state, damage_type='skill', off_field=True)
        assert all(buff_source(buff)[0] != 'external' for buff in buffs)
        assert all(buff_owner(buff) == character.id for buff in buffs)
    assert state == before
    assert collector.select(kind='buff_collected')
    assert not collector.select(kind='equipment_trigger')


def test_raw_equipment_effect_origin_survives_copy_serialization_and_later_action():
    from gi_simulator import ActionRequest, PartyMember, Skill, calculate_action
    from gi_simulator.equipment.runtime import on_event
    from gi_simulator.engine.effects import apply_effects
    from gi_simulator.models import AppliedEffect
    from gi_simulator.models.events import ReactionEvent

    owner = load_character('kaeya')
    build = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={}, sets={'scrolloftheheroofcindercity': 4})
    request = ActionRequest(action=Skill(name='test', element='cryo', multiplier=100),
        party=[PartyMember(character=owner, artifacts=build),
               PartyMember(character=load_character('barbara'))])
    # A public low-level callback can create effects before tracing is enabled.
    effects = on_event(request, ReactionEvent(source_id=owner.id, reaction='freeze',
                                            elements=['hydro', 'cryo']))
    carried = [AppliedEffect.model_validate_json(effect.model_copy(deep=True).model_dump_json())
               for effect in effects.applied_effects]
    assert all(effect.origin.owner_id == owner.id for effect in carried)
    updated = apply_effects(request, carried)
    result = calculate_action(updated)
    entries = [entry for entry in result.trace if entry.kind == 'buff_used'
               and entry.mechanism_id == 'artifact:scrolloftheheroofcindercity.reaction_bonus']
    assert entries and all(entry.details['owner_id'] == owner.id for entry in entries)
    assert not any(entry.kind == 'equipment_trigger' and
                   entry.mechanism_id == 'artifact:scrolloftheheroofcindercity.reaction_bonus'
                   for entry in result.trace)
