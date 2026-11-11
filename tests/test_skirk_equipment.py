"""Equipment conditions use current snapshots and post-damage state transitions."""
from gi_simulator import AzurelightState, FinaleState
import json
from pathlib import Path
import pytest
from gi_simulator import (
    ActionRequest, EquipmentState, HitContext, PartyMember, SimulationRequest, SkirkState, Skill,
    apply_action_result, artifacts_from_stats, calculate_action, calculate_damage, load_character,
    load_weapon, make_followup_request,
)
from gi_simulator.skills.skirk import actions as skirk
from gi_simulator.engine.stats import resolve_combat_stats
from gi_simulator.data.weapons import read_weapon_data

ID=10000114
FINALE='finaleofthedeepgalleries'


def artifacts(count=4):
    return artifacts_from_stats(main_stats=dict(sands='attack_percent',goblet='cryo_damage_bonus',circlet='crit_damage'),
                                substats={},sets={FINALE:count})


def damage(character=None, *, kind='normal', state=None, build=None, weapon=None):
    return calculate_damage(SimulationRequest(character=character or load_character('skirk'), artifacts=build,
        weapon=weapon, equipment_state=state, skill=Skill(name='test',element='cryo',damage_type=kind,multiplier=100)))


@pytest.mark.parametrize('alias',['azurelight','苍耀','11517',11517])
def test_azurelight_aliases_and_base_stats(alias):
    weapon=load_weapon(alias)
    assert weapon.key=='azurelight'
    summary=weapon.to_display_dict()
    assert summary['base_attack']==pytest.approx(674.3322,abs=.01)
    assert summary['crit_rate']==pytest.approx(22.0512)
    assert 'crit_damage' not in summary
    character=load_character('kaeya')
    before=resolve_combat_stats(character,[]).stats
    after=resolve_combat_stats(character,[],weapon=weapon).stats
    assert after['crit_rate']-before['crit_rate']==pytest.approx(.220512)
    assert after['crit_damage']==before['crit_damage']
    assert after['attack']-before['attack']==pytest.approx(summary['base_attack'])


@pytest.mark.parametrize('rank,attack,crit',[(1,.48,.4),(2,.60,.5),(3,.72,.6),(4,.84,.7),(5,.96,.8)])
def test_azurelight_dynamic_energy_and_refinement(rank,attack,crit):
    character=load_character('kaeya');weapon=load_weapon('azurelight',refinement=rank)
    baseline=resolve_combat_stats(character,[],weapon=weapon).stats
    state=EquipmentState(energy=0, effects={'weapon:azurelight': AzurelightState(active=True)})
    active=resolve_combat_stats(character,[],weapon=weapon,equipment_state=state).stats
    assert active['attack']==pytest.approx(baseline['attack']*(1+attack))
    assert active['crit_damage']==pytest.approx(baseline['crit_damage']+crit)
    state.energy=1
    nonzero=resolve_combat_stats(character,[],weapon=weapon,equipment_state=state).stats
    assert nonzero['attack']==pytest.approx(baseline['attack']*(1+attack/2))
    assert nonzero['crit_damage']==baseline['crit_damage']
    state.effect('weapon:azurelight').active=False
    assert resolve_combat_stats(character,[],weapon=weapon,equipment_state=state).stats==baseline


def test_unknown_energy_rejected_and_skirk_energy_separate():
    weapon=load_weapon('azurelight')
    with pytest.raises(ValueError,match='energy'):
        damage(load_character('kaeya'), weapon=weapon, state=EquipmentState(effects={'weapon:azurelight': AzurelightState(active=True)}))
    assert damage(weapon=weapon, state=EquipmentState(effects={'weapon:azurelight': AzurelightState(active=True)})).non_critical>damage(weapon=weapon).non_critical
    with pytest.raises(ValueError,match='separate'):
        damage(weapon=weapon, state=EquipmentState(energy=50, effects={'weapon:azurelight': AzurelightState(active=True)}))
    with pytest.raises(ValueError,match='matching weapon'):
        PartyMember(character=load_character('escoffier'),weapon=weapon)
    with pytest.raises(ValueError,match='matching weapon'):
        PartyMember(character=load_character('skirk'),weapon=load_weapon('香韵奏者'))


def test_cast_trigger_and_miss_window_general_sword_character():
    req=ActionRequest(action=Skill(name='cast',element='cryo',damage_type='skill',multiplier=100),
        party=[PartyMember(character=load_character('kaeya'),weapon=load_weapon('苍耀'))],
        cast_type='skill',equipment_states={10000015:EquipmentState(energy=0)})
    result=calculate_action(req)
    assert result.equipment_states[10000015].effect('weapon:azurelight').active
    assert any(e.duration==12 for e in result.state_events)
    assert '苍耀·零能量' in result.buff_log[0]
    req.hit=False
    assert calculate_action(req).equipment_states[10000015].effect('weapon:azurelight').active
    req.cast_type=None
    assert not calculate_action(req).equipment_states[10000015].effect('weapon:azurelight').active


@pytest.mark.parametrize('count,kind,expected',[(1,'normal',0),(2,'normal',.15),(3,'normal',.15),
    (4,'normal',.75),(4,'burst',.75),(4,'charged',.15),(4,'skill',.15),(4,'plunge',.15)])
def test_finale_threshold_and_types(count,kind,expected):
    result=damage(kind=kind,build=artifacts(count))
    # Ice goblet is present in each build.
    assert result.breakdown.damage_bonus_multiplier==pytest.approx(1+.466+expected)


def test_finale_nonzero_energy_and_independent_blocks():
    char=load_character('kaeya');build=artifacts()
    with pytest.raises(ValueError,match='energy'):
        damage(char,build=build)
    assert damage(char,build=build,state=EquipmentState(energy=1)).breakdown.damage_bonus_multiplier==pytest.approx(1+.466+.15)
    state=EquipmentState(energy=0, effects={'artifact:finaleofthedeepgalleries': FinaleState(burst_blocked=True)})
    assert damage(char,build=build,state=state).breakdown.damage_bonus_multiplier==pytest.approx(1+.466+.75)
    assert damage(char,build=build,state=state,kind='burst').breakdown.damage_bonus_multiplier==pytest.approx(1+.466+.15)
    state.effect('artifact:finaleofthedeepgalleries').burst_blocked=False  # Caller confirms six seconds have elapsed.
    assert damage(char,build=build,state=state,kind='burst').breakdown.damage_bonus_multiplier==pytest.approx(1+.466+.75)


def test_finale_damage_blocks_after_hit_not_cast_or_miss():
    req=ActionRequest(action=skirk.cast_normal_attack_1(),party=[PartyMember(character=load_character('skirk'),artifacts=artifacts())])
    result=calculate_action(req)
    assert result.equipment_states[ID].effect('artifact:finaleofthedeepgalleries').burst_blocked
    assert not result.equipment_states[ID].effect('artifact:finaleofthedeepgalleries').normal_blocked
    assert any(e.key=='finale_burst_blocked' and e.duration==6 for e in result.state_events)
    req.hit=False
    assert ID not in calculate_action(req).equipment_states
    req.hit=True
    req.action=skirk.cast_burst_extinction()
    req.character_states={ID:SkirkState(stance='flash',subtlety=45)}
    assert ID not in calculate_action(req).equipment_states


def test_finale_c1_and_c6_actual_damage_types_and_carry():
    req=ActionRequest(action=skirk.cast_hold_skill(),party=[PartyMember(character=load_character('skirk'),artifacts=artifacts(),constellation=6)],
        character_states={ID:SkirkState(void_rifts=1)})
    result=calculate_action(req);req=apply_action_result(req,result)
    hit=calculate_action(make_followup_request(req,result.followups[0]))
    assert ID not in hit.equipment_states  # C1 is charged, no block.
    req=apply_action_result(req,hit)
    req.action=skirk.cast_burst_ruin()
    result=calculate_action(req)
    assert result.equipment_states[ID].effect('artifact:finaleofthedeepgalleries').normal_blocked
    assert len(result.followups)==1
    req=apply_action_result(req,result)
    hit=calculate_action(make_followup_request(req,result.followups[0]))
    assert hit.damages[0].breakdown.damage_bonus_multiplier==pytest.approx(1+.466+.75)


def test_invalid_azurelight_upstream_passive_is_rejected(tmp_path):
    import shutil
    fixture=Path(__file__).with_name('fixtures')/'weapons'
    shutil.copytree(fixture,tmp_path,dirs_exist_ok=True)
    path=tmp_path/'ChineseSimplified/weapons/azurelight.json'
    data=json.loads(path.read_text(encoding="utf-8"));data['r1']['description']=data['r1']['description'].replace('12秒','15秒')
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='description changed'):
        read_weapon_data('azurelight',tmp_path)
