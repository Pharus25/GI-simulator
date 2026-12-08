"""Role mechanics and ordering against independent arithmetic and pinned fixtures."""
from gi_simulator.skills.vodyanitsa.definition import DEFINITION
from gi_simulator.skills.vodyanitsa.validation import validate_data as validate_vodyanitsa_data
from gi_simulator import TenacityInputs
from gi_simulator.skills.vodyanitsa.models import VodyanitsaReport
import json
from pathlib import Path
import pytest
from gi_simulator import (
    ActionRequest, PartyMember, Skill, Buff, VodyanitsaState, load_character,
    calculate_action, apply_action_result, initialize_health, switch_active_member,
    expire_vodyanitsa, record_combat_events, StellarDamageEvent, VortexEvent,
    load_skill_parameters, load_constellations, SplendorTriggers, load_weapon,
)
from gi_simulator.skills.vodyanitsa import actions as v
from gi_simulator.skills.furina import actions as furina
from gi_simulator.skills.skirk import actions as skirk
from gi_simulator.engine.member_stats import resolve_member_stats

ID = 10000140
FIXTURES = Path(__file__).with_name('fixtures') / 'vodyanitsa'


def request(cons=0, *, hp=65000):
    r = ActionRequest(action=v.cast_skill(), party=[
        PartyMember(character=load_character('vodyanitsa'), constellation=cons),
        PartyMember(character=load_character('kaeya')),
        PartyMember(character=load_character('barbara'))])
    if hp is not None:
        r.party[0].buffs.append(Buff(name='test HP', flat_hp=hp - resolve_member_stats(r, 0)['hp']))
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    data = json.loads((FIXTURES / 'stats/talents.json').read_text())['vodyanitsa']
    component = DEFINITION.components[key]
    combat, param, element, scaling = component.rule
    dtype = component.damage_type
    s = v.damage(key, level)
    assert s.multiplier == pytest.approx(data[combat][param][level - 1])
    assert s.scaling_stat.value == scaling and s.damage_type == dtype
    assert s.element.name == 'HYDRO'


def test_fixture_validation_and_parameters():
    validate_vodyanitsa_data(FIXTURES)
    assert load_constellations(ID)['name'] == '沃雅妮莎'
    assert load_skill_parameters('vodyanitsa')['heal_percent'] == DEFINITION.parameter('combat2', 'param6', 10)


@pytest.mark.parametrize('cons', range(7))
def test_levels_and_periodic_no_double_upgrade(cons):
    r, result = step(request(cons), v.cast_skill(), hit=False)
    level = 13 if cons >= 3 else 10
    assert r.character_states[ID].skill_level == level
    assert {e.interval for e in result.periodic_effects} == {1.5, 3}
    assert {e.duration for e in result.periodic_effects} == {25 if cons >= 2 else 16}
    assert r.character_states[ID].lead_remaining == 25
    assert r.character_states[ID].chorus_remaining == 10
    assert {event.key: (event.duration, event.amount) for event in result.state_events
            if event.key in ('vodyanitsa.lead', 'vodyanitsa.chorus')} == {
        'vodyanitsa.lead': (30, 25), 'vodyanitsa.chorus': (30, 10),
    }
    assert not result.applied_effects
    r, tick = step(r, result.periodic_effects[0].action)
    assert tick.damages[0].breakdown.effective_talent_level == level
    _, burst = step(r, v.cast_burst())
    assert burst.damages[0].breakdown.effective_talent_level == (13 if cons >= 5 else 10)
    _, final = step(r, v.cast_burst(level=10, level_mode='final'))
    assert final.damages[0].breakdown.effective_talent_level == 10


@pytest.mark.parametrize('hp,addition', [(39000, 0), (40000, 0), (40500, 70), (65000, 3500), (70000, 3500)])
def test_shared_charges_current_hp_boundaries(hp, addition):
    r, _ = step(request(hp=hp), v.cast_skill(), hit=False)
    hit = Skill(name='ice', multiplier=100, element='cryo', damage_type='normal')
    r, result = step(r, hit, caster_index=1, active_index=1)
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx(addition)
    assert r.character_states[ID].lead_remaining == 24
    r, _ = step(r, hit, caster_index=2, active_index=1)
    assert r.character_states[ID].chorus_remaining == 9
    assert r.character_states[ID].lead_remaining == 24
    r, _ = step(r, hit, hit=False)
    assert r.character_states[ID].chorus_remaining == 9
    r = expire_vodyanitsa(r, 'chorus')
    _, result = step(r, hit)
    assert result.damages[0].breakdown.additive_base_damage == 0


def test_refresh_exhaustion_and_song_expiry_are_independent():
    r, _ = step(request(), v.cast_skill())
    assert r.character_states[ID].lead_remaining == 24
    r = expire_vodyanitsa(r, 'song')
    assert r.character_states[ID].lead_remaining == 24
    with pytest.raises(ValueError, match='active song'):
        step(r, v.cast_horn_tick())
    r.character_states[ID].lead_remaining = 1
    hit = Skill(name='hydro', multiplier=100, element='hydro', damage_type='normal')
    r, first = step(r, hit)
    r, second = step(r, hit)
    assert first.damages[0].breakdown.additive_base_damage == pytest.approx(3500)
    assert second.damages[0].breakdown.additive_base_damage == 0
    r, _ = step(r, v.cast_skill(), hit=False)
    assert r.character_states[ID].lead_remaining == 25


def test_reduction_only_after_triggering_hit_and_burst_bonus():
    r, initial = step(request(), v.cast_skill())
    assert initial.damages[0].breakdown.resistance_multiplier == pytest.approx(.9)
    _, tick = step(r, v.cast_horn_tick())
    assert tick.damages[0].breakdown.resistance_multiplier == pytest.approx(1.1)
    _, burst = step(r, v.cast_burst())
    assert burst.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.864)
    r = expire_vodyanitsa(r, 'song')
    _, burst = step(r, v.cast_burst())
    assert burst.damages[0].breakdown.damage_bonus_multiplier == 1


@pytest.mark.parametrize('cons', [2, 6])
def test_c2_follows_active_member_and_c6_expands(cons):
    r, _ = step(request(cons), v.cast_skill())
    r, _ = step(r, v.cast_horn_tick())
    r, _ = switch_active_member(r, 1)
    hit = Skill(name='ice', multiplier=100, element='cryo')
    _, front = step(r, hit, caster_index=1)
    _, back = step(r, hit, caster_index=2)
    assert front.damages[0].effective_crit_damage == 1
    assert back.damages[0].effective_crit_damage == (1 if cons == 6 else .5)
    r = expire_vodyanitsa(r, 'c2')
    _, expired = step(r, hit, caster_index=1)
    assert expired.damages[0].effective_crit_damage == .5


@pytest.mark.parametrize('ratio,boost,layers', [(.399, 1.5, 0), (.4, 1, 1), (1, 1, 1)])
def test_c4_preheal_boundary_c1_uses_preheal_hp(ratio, boost, layers):
    r = initialize_health(request(4), {10000015: ratio})
    r, _ = step(r, v.cast_skill())
    r, _ = switch_active_member(r, 1)
    maximum = resolve_member_stats(r, 0)['hp']
    r, result = step(r, v.cast_healing_tick())
    base = DEFINITION.parameter('combat2', 'param5', 13) + maximum * DEFINITION.parameter('combat2', 'param6', 13)
    assert result.healings[0].healing.amount == pytest.approx(base * boost)
    assert result.healings[0].target_id == 10000015
    assert len(r.character_states[ID].c4_layers) == layers
    assert all(e.buff.flat_attack == pytest.approx(maximum * .008) for e in result.applied_effects)


def test_c4_requires_health_and_layers_expire_independently():
    r, _ = step(request(4), v.cast_skill())
    with pytest.raises(ValueError, match='health before healing'):
        step(r, v.cast_healing_tick())
    r = initialize_health(r, {ID: .8})
    for _ in range(4):
        r, _ = step(r, v.cast_healing_tick())
    assert r.character_states[ID].c4_layers == [2, 3, 4]
    ratio = r.health_states[ID].current / r.health_states[ID].maximum
    expired = expire_vodyanitsa(r, 'c4', layer_id=3)
    assert expired.character_states[ID].c4_layers == [2, 4]
    assert r.character_states[ID].c4_layers == [2, 3, 4]
    assert expired.health_states[ID].current / expired.health_states[ID].maximum == pytest.approx(ratio)


def test_stellar_branch_external_damage_and_order():
    r, _ = step(request(6), v.cast_skill())
    r, _ = step(r, v.cast_horn_tick())
    events = [VortexEvent(kind='vortex_created', source_id=ID),
              StellarDamageEvent(source_id=10000015, base_damage=1000)]
    before = r.model_copy(deep=True)
    result = record_combat_events(r, events)
    assert r == before
    modifier = result.character_reports.get(10000140, VodyanitsaReport()).stellar_modifiers[0]
    assert modifier.base_damage == 1000 and modifier.additive_base_damage == 6500
    assert modifier.crit_damage_bonus == .6 and modifier.elevation == .25
    assert modifier.anemo_resistance_shred == pytest.approx(.35)
    r = apply_action_result(r, result)
    remaining = r.character_states[ID].lead_remaining
    r, hit = step(r, Skill(name='ice', element='cryo', multiplier=100, damage_type='normal'))
    assert hit.damages[0].breakdown.additive_base_damage == 0
    assert r.character_states[ID].lead_remaining == remaining
    r = apply_action_result(r, record_combat_events(r, [VortexEvent(kind='vortex_detonated', source_id=ID)]))
    assert r.character_states[ID].vortex_afterglow
    r = expire_vodyanitsa(r, 'vortex_afterglow')
    _, hit = step(r, Skill(name='ice', element='cryo', multiplier=100, damage_type='normal'))
    assert hit.damages[0].breakdown.additive_base_damage == pytest.approx(3500)


def test_starlight_conversion_radiance_and_state_roundtrip():
    r = request()
    r = apply_action_result(r, record_combat_events(r, [VortexEvent(kind='starlight_created', source_id=10000015)]))
    r, result = step(r, v.cast_skill())
    assert r.character_states[ID].vortex_present
    assert any(e.effect_id == 'vodyanitsa.anemo_shred' for e in result.applied_effects)
    result = record_combat_events(r, [VortexEvent(kind='radiance_entered', source_id=10000015)])
    assert result.state_events[0].amount == 4
    state = r.character_states[ID]
    assert VodyanitsaState.model_validate_json(state.model_dump_json()) == state
    with pytest.raises(ValueError):
        VodyanitsaState(lead_remaining=26)
    with pytest.raises(ValueError):
        VodyanitsaState(chorus_remaining=11)


def test_party_skill_bonus_and_furina_health_integration():
    r = request(3)
    r.party[2] = PartyMember(character=load_character('skirk'))
    r, _ = step(r, v.cast_skill())
    assert r.character_states[ID].skill_level == 14
    r, result = step(r, v.cast_horn_tick())
    assert result.damages[0].breakdown.effective_talent_level == 14
    r = request()
    r.party[2] = PartyMember(character=load_character('furina'), weapon=load_weapon('静水流涌之辉'))
    r = initialize_health(r, {10000015: .5})
    r, _ = step(r, furina.cast_burst(), caster_index=2)
    r, _ = step(r, v.cast_skill(), caster_index=0, active_index=1)
    r, result = step(r, v.cast_healing_tick(), equipment_inputs={10000089: {'weapon:splendoroftranquilwaters': SplendorTriggers(teammate_ready=True)}})
    assert result.health_events[0].effective > 0
    assert r.character_states[10000089].fanfare > 0
    assert r.equipment_states[10000089].effect('weapon:splendoroftranquilwaters').hp_stacks == 1


@pytest.mark.parametrize('set_key', ['千岩牢固', '烬城勇者绘卷'])
def test_four_member_team_with_equipment(set_key):
    from gi_simulator import artifacts_from_stats, HitContext, ReactionEvent
    from gi_simulator.skills.escoffier import actions as escoffier
    r = ActionRequest(action=furina.cast_burst(), caster_index=2, active_index=2, party=[
        PartyMember(character=load_character('vodyanitsa'), weapon=load_weapon('讨龙英杰谭', refinement=5),
            artifacts=artifacts_from_stats(main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
                                           substats={}, sets={set_key: 4})),
        PartyMember(character=load_character('skirk')),
        PartyMember(character=load_character('furina')),
        PartyMember(character=load_character('escoffier'))])
    r = initialize_health(r, {10000114: .5})
    r = apply_action_result(r, calculate_action(r))
    r, _ = switch_active_member(r, 0)
    r, _ = step(r, v.cast_skill(), caster_index=0, hit_contexts=[HitContext(equipment_inputs={10000140: {'artifact:tenacityofthemillelith': TenacityInputs(ready=True)}} if set_key == '千岩牢固' else {})])
    r, _ = switch_active_member(r, 1)
    r, result = step(r, v.cast_healing_tick())
    assert result.healings[0].target_id == 10000114 and result.health_events[0].effective > 0
    r = apply_action_result(r, record_combat_events(r, [ReactionEvent(source_id=ID, reaction='freeze', elements=['hydro', 'cryo'])]))
    r, _ = step(r, skirk.cast_skill(), caster_index=1)
    r, result = step(r, skirk.cast_flash_normal_attack_1())
    assert result.damages[0].expected > 0
    assert any('讨龙' in line for line in result.buff_log)
    r, result = step(r, escoffier.cast_skill_tick(), caster_index=3)
    assert result.damages[0].breakdown.additive_base_damage > 0
    assert r.character_states[10000089].fanfare > 0


def test_changed_linked_talent_reference_rejected(tmp_path):
    import shutil
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/vodyanitsa.json'
    record = json.loads(path.read_text(encoding='utf-8'))
    record['passive2']['descriptionRaw'] = record['passive2']['descriptionRaw'].replace('N11400001', 'N00000000')
    path.write_text(json.dumps(record), encoding='utf-8')
    with pytest.raises(ValueError, match='linked talent references changed'):
        validate_vodyanitsa_data(tmp_path)


@pytest.mark.parametrize('cons, count', [(0, 5), (2, 8)])
def test_horn_hits_generate_one_hydro_particle_each(cons, count):
    from gi_simulator import ActionCommand, BattleRequest, Rotation, Wait, simulate_battle
    out = simulate_battle(BattleRequest(party=[dict(character='vodyanitsa', constellation=cons)],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=1700)])]))
    spawns = [e for e in out.logs if e.kind == 'particles_spawn']
    # 战技释放不产球；唤春角笛每 3 秒命中一次，各产 1 个水元素微粒（二命延长遥久之歌 9 秒）。
    assert [e.frame for e in spawns] == [180 * (i + 1) for i in range(count)]
    assert all(e.details['count'] == 1 and e.details['element'] == 'hydro' for e in spawns)
