"""Explicit triggers, independent expiry and non-stacking equipment effects."""
from gi_simulator import FavoniusInputs, TenacityInputs
import json
from pathlib import Path
import pytest
from gi_simulator import (
    ActionRequest, PartyMember, Skill, Buff, HitContext, WeaponBuild,
    load_character, load_weapon, artifacts_from_stats, calculate_action,
    apply_action_result, switch_active_member, active_buffs, record_combat_events,
    ReactionEvent, NightsoulBurstEvent, StellarDamageEvent, EquipmentState,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import sum_buffs
from gi_simulator.data.weapons import read_weapon_data


def artifacts(key, count=4):
    return artifacts_from_stats(main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
                                substats={}, sets={key: count})


def party(weapon='西风剑'):
    return ActionRequest(action=Skill(name='hit', element='hydro', multiplier=100, damage_type='skill'),
        party=[PartyMember(character=load_character('kaeya'), weapon=load_weapon(weapon)),
               PartyMember(character=load_character('barbara'))])


@pytest.mark.parametrize('key', ['西风剑', 'favoniussword', 11401, '讨龙英杰谭', 'thrillingtalesofdragonslayers', 14302])
@pytest.mark.parametrize('rank', [1, 2, 3, 4, 5])
def test_new_weapon_aliases_refinements_and_roundtrip(key, rank):
    weapon = load_weapon(key, refinement=rank)
    assert WeaponBuild.model_validate_json(weapon.model_dump_json()) == weapon
    view = weapon.to_display_dict()
    if weapon.key == 'favoniussword':
        assert view['rarity'] == 4 and view['energy_recharge'] == pytest.approx(61.2533, rel=.001)
        assert view['passive']['probability'] == pytest.approx(.5 + rank * .1)
        assert view['passive']['cooldown'] == 13.5 - rank * 1.5
    else:
        assert view['rarity'] == 3 and view['hp_percent'] == pytest.approx(35.19, rel=.001)
        assert view['passive']['attack_percent'] == 18 + rank * 6


def test_weapon_stats_affect_hp_and_energy_not_crit():
    r = party()
    stats = resolve_member_stats(r, 0)
    from enka.enums.gi import FightPropType
    recharge = r.party[0].character.stats[FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY].value
    assert stats['energy_recharge'] == pytest.approx(recharge + r.party[0].weapon.to_display_dict()['energy_recharge'] / 100)
    naked = resolve_member_stats(r, 1)['hp']
    r.party[1].weapon = load_weapon('讨龙英杰谭')
    from enka.enums.gi import FightPropType
    base = r.party[1].character.stats[FightPropType.FIGHT_PROP_BASE_HP].value
    assert resolve_member_stats(r, 1)['hp'] == pytest.approx(naked + base * r.party[1].weapon.to_display_dict()['hp_percent'] / 100)
    assert resolve_member_stats(r, 1)['crit_damage'] == .5
    with pytest.raises(ValueError, match='weapon type'):
        PartyMember(character=load_character('vodyanitsa'), weapon=load_weapon('西风剑'))


@pytest.mark.parametrize('hit,critical,ready,proc,active,expected', [
    (True, True, True, True, 0, 1), (False, True, True, True, 0, 0),
    (True, False, True, True, 0, 0), (True, True, False, True, 0, 0),
    (True, True, True, False, 0, 0), (True, True, True, True, 1, 0)])
def test_favonius_explicit_conditions(hit, critical, ready, proc, active, expected):
    r = party()
    r.active_index = active
    r.hit_contexts = [HitContext(hit=hit, critical=critical, equipment_inputs={10000015: {'weapon:favoniussword': FavoniusInputs(ready=ready, proc=proc)}})]
    before = r.model_copy(deep=True)
    result = calculate_action(r)
    assert r == before and len(result.energy_events) == expected
    if expected:
        assert result.energy_events[0].kind == 'particles'
        assert result.energy_events[0].amount == 3 and result.energy_events[0].target_id is None
    carried = apply_action_result(r, result)
    assert carried.hit_contexts is None and not carried.combat_events
    assert carried.equipment_states.get(10000015, EquipmentState()).energy is None


def test_favonius_r5_needs_no_random_outcome_but_requires_gate():
    r = party()
    r.party[0].weapon = load_weapon('西风剑', refinement=5)
    r.hit_contexts = [HitContext(critical=True)]
    with pytest.raises(ValueError, match='favonius_ready'):
        calculate_action(r)
    r.hit_contexts = [HitContext(critical=True, equipment_inputs={10000015: {'weapon:favoniussword': FavoniusInputs(ready=True)}})]
    assert len(calculate_action(r).energy_events) == 1


def test_thrilling_tales_target_cooldown_and_no_transfer():
    r = party()
    r.party.append(PartyMember(character=load_character('vodyanitsa'), weapon=load_weapon('讨龙英杰谭', refinement=5)))
    r.active_index = 2
    before = r.model_copy(deep=True)
    r, events = switch_active_member(r, 0)
    assert not before.party[0].buffs
    assert events[-1].duration == 20
    assert sum_buffs(active_buffs(r.party[0].buffs))['attack_percent'] == .48
    r, _ = switch_active_member(r, 1)
    assert not r.party[1].buffs
    r, _ = switch_active_member(r, 2)
    r, _ = switch_active_member(r, 1)
    assert not r.party[1].buffs
    r.equipment_states[10000140].effect('weapon:thrillingtalesofdragonslayers').ready = True
    r, _ = switch_active_member(r, 2)
    same, events = switch_active_member(r, 2)
    assert not events and same.equipment_states[10000140].effect('weapon:thrillingtalesofdragonslayers').ready
    r, _ = switch_active_member(r, 1)
    assert sum_buffs(active_buffs(r.party[1].buffs))['attack_percent'] == .48


def test_tenacity_static_hp_and_hit_gate():
    r = party()
    r.party[0].weapon = None
    r.party[0].artifacts = artifacts('千岩牢固')
    r.active_index = 1
    with pytest.raises(ValueError, match='tenacity_ready'):
        calculate_action(r)
    r.hit_contexts = [HitContext(equipment_inputs={10000015: {'artifact:tenacityofthemillelith': TenacityInputs(ready=False)}})]
    assert not calculate_action(r).applied_effects
    r.hit_contexts = [HitContext(equipment_inputs={10000015: {'artifact:tenacityofthemillelith': TenacityInputs(ready=True)}})]
    result = calculate_action(r)
    assert len(result.applied_effects) == 2
    assert all(e.duration == 3 and e.buff.shield_strength == .3 for e in result.applied_effects)
    r = apply_action_result(r, result)
    assert resolve_member_stats(r, 1)['shield_strength'] == .3


def test_scroll_two_piece_energy_and_four_piece_independent_windows():
    r = party()
    r.party[0].artifacts = artifacts('烬城勇者绘卷', 2)
    result = record_combat_events(r, [NightsoulBurstEvent(source_id=10000014),
        ReactionEvent(source_id=10000015, reaction='freeze', elements=['hydro', 'cryo'])])
    assert not result.applied_effects
    assert result.energy_events[0].kind == 'direct_energy' and result.energy_events[0].amount == 6
    r.party[0].artifacts = artifacts('烬城勇者绘卷')
    r.active_index = 1
    result = record_combat_events(r, [ReactionEvent(source_id=10000015, reaction='freeze',
        elements=['hydro', 'cryo'], nightsoul_blessing=True)])
    assert {e.duration for e in result.applied_effects} == {15, 20}
    r = apply_action_result(r, result)
    from enka.enums.gi import Element
    totals = sum_buffs(active_buffs(r.party[1].buffs))
    assert totals['elemental_damage_bonus'] == {Element.HYDRO: .4, Element.CRYO: .4}
    r.party[1].buffs = [e for e in r.party[1].buffs if e.duration != 15]
    assert sum_buffs(active_buffs(r.party[1].buffs))['elemental_damage_bonus'][Element.CRYO] == .28


def test_scroll_holders_do_not_stack_and_expired_source_reveals_other():
    r = party()
    for m in r.party:
        m.artifacts = artifacts('烬城勇者绘卷')
    result = record_combat_events(r, [ReactionEvent(source_id=source, reaction='freeze',
        elements=['hydro', 'cryo']) for source in (10000015, 10000014)])
    r = apply_action_result(r, result)
    assert len(r.party[0].buffs) == 4
    assert len(active_buffs(r.party[0].buffs)) == 2
    r.party[0].buffs = [e for e in r.party[0].buffs if e.source_id != 10000014]
    assert len(active_buffs(r.party[0].buffs)) == 2
    assert all(value == .12 for value in sum_buffs(active_buffs(r.party[0].buffs))['elemental_damage_bonus'].values())


def test_reaction_validation_and_non_owner_does_not_trigger_scroll():
    with pytest.raises(ValueError, match='Elements do not match'):
        ReactionEvent(source_id=10000015, reaction='freeze', elements=['pyro', 'cryo'])
    r = party()
    r.party[0].artifacts = artifacts('烬城勇者绘卷')
    assert not record_combat_events(r, [ReactionEvent(source_id=10000014, reaction='freeze',
        elements=['hydro', 'cryo'])]).applied_effects
    with pytest.raises(ValueError, match='belong'):
        record_combat_events(r, [NightsoulBurstEvent(source_id=1)])


@pytest.mark.parametrize('ongoing,triggered', [(False, True), (True, False)])
def test_scroll_ignores_ongoing_burning(ongoing, triggered):
    """gcsim 只在燃烧开始时发出 OnBurning：燃烧进行中的再次附着不触发绘卷四件套。"""
    r = ActionRequest(action=Skill(name='hit', element='pyro', multiplier=100, damage_type='skill'),
        party=[PartyMember(character=load_character('xiangling'), artifacts=artifacts('烬城勇者绘卷')),
               PartyMember(character=load_character('nahida'))])
    event = ReactionEvent(source_id='xiangling', reaction='burning', elements=['pyro', 'dendro'], ongoing=ongoing)
    assert bool(record_combat_events(r, [event]).applied_effects) is triggered


@pytest.mark.parametrize('key', ['favoniussword', 'thrillingtalesofdragonslayers'])
@pytest.mark.parametrize('mutation', ['rarity', 'refinement', 'description'])
def test_new_weapon_records_fail_closed(tmp_path, key, mutation):
    import shutil
    fixture = Path(__file__).with_name('fixtures') / 'weapons'
    shutil.copytree(fixture, tmp_path, dirs_exist_ok=True)
    path = tmp_path / f'ChineseSimplified/weapons/{key}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    if mutation == 'rarity': data['rarity'] = 5
    if mutation == 'refinement': data['r1']['values'] = ['99%']
    if mutation == 'description': data['r1']['description'] += 'changed'
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid genshin-db weapon'):
        read_weapon_data(key, tmp_path)


@pytest.mark.parametrize('key', ['tenacityofthemillelith', 'scrolloftheheroofcindercity'])
def test_new_artifact_description_change_is_rejected(tmp_path, key):
    from gi_simulator.data.artifacts import read_artifact_set
    relative = f'ChineseSimplified/artifacts/{key}.json'
    data = json.loads((Path(__file__).with_name('fixtures') / 'vodyanitsa' / relative).read_text(encoding='utf-8'))
    data['effect4Pc'] += 'changed'
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='description changed'):
        read_artifact_set(key, tmp_path)
