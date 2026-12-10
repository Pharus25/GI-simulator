"""Skirk's explicit state and damage arithmetic, including mixed-party interactions."""
from gi_simulator import SkirkInputs, SkirkHitInputs
import copy
import json
from pathlib import Path

import pytest
from gi_simulator import (
    ActionRequest, EscoffierState, HitContext, PartyMember,
    SimulationRequest, SkirkState, apply_action_result, calculate_action,
    calculate_damage, load_character, make_followup_request,
)
from gi_simulator.skills.skirk import actions as skirk
from gi_simulator.skills.escoffier import actions as escoffier
from gi_simulator.skills.skirk.definition import DEFINITION
parameter = DEFINITION.parameter

ID = 10000114


def request(action=None, *, cons=0, state=None, party=False):
    members = [PartyMember(character=load_character('skirk'), constellation=cons)]
    if party:
        members += [PartyMember(character=load_character(key)) for key in ('escoffier', 'kaeya', 'barbara')]
    return ActionRequest(action=action or skirk.cast_skill(), party=members,
                         character_states={ID: state or SkirkState()})


def carry(req, action, **kwargs):
    req = req.model_copy(deep=True, update={'action': action, 'followup': None, 'hit_contexts': None, **kwargs})
    result = calculate_action(req)
    return apply_action_result(req, result), result


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_component_mapping_matches_pinned_arrays(key, level):
    fixture = json.loads(Path(__file__).with_name('fixtures').joinpath('skirk/stats/talents.json').read_text())['skirk']
    component = DEFINITION.components[key]
    combat, param, element, _ = component.rule
    kind = component.damage_type
    skill = getattr(skirk, key)(level=level)
    assert skill.multiplier == pytest.approx(fixture[combat][param][level - 1])
    assert skill.damage_type == kind
    assert skill.element.name == ('NONE' if element == 'none' else 'CRYO')


@pytest.mark.parametrize('cons,skill_level,burst_level', [(0,10,10),(2,10,10),(3,10,13),(4,10,13),(5,13,13),(6,13,13)])
def test_constellation_talent_order(cons, skill_level, burst_level):
    req = request(skirk.cast_flash_normal_attack_1(), cons=cons, state=SkirkState(stance='flash', subtlety=45))
    assert calculate_action(req).damages[0].breakdown.skill_multiplier == skirk.flash_normal_attack_1(level=skill_level).multiplier
    req = request(skirk.cast_burst_ruin(), cons=cons, state=SkirkState(subtlety=50))
    assert calculate_action(req).damages[0].breakdown.skill_multiplier == skirk.burst_slash(level=burst_level).multiplier


def test_party_bonus_and_final_level_apply_once_to_both_characters():
    req = request(skirk.cast_flash_normal_attack_1(), cons=5, party=True, state=SkirkState(stance='flash', subtlety=45))
    assert calculate_action(req).damages[0].breakdown.skill_multiplier == skirk.flash_normal_attack_1(level=14).multiplier
    req.action = skirk.cast_flash_normal_attack_1(level=14, level_mode='final')
    assert calculate_action(req).damages[0].breakdown.skill_multiplier == skirk.flash_normal_attack_1(level=14).multiplier
    req.character_states[ID] = SkirkState()
    req = req.model_copy(update={'action': escoffier.cast_skill_tick(), 'caster_index': 1, 'active_index': 1})
    req.party[1].constellation = 3
    assert calculate_action(req).damages[0].breakdown.skill_multiplier == escoffier.skill_tick(level=14).multiplier
    req.party.pop()  # all Cryo no longer qualifies
    assert calculate_action(req).damages[0].breakdown.skill_multiplier == escoffier.skill_tick(level=13).multiplier


@pytest.mark.parametrize('factory,count', [(skirk.cast_normal_attack_3,2),(skirk.cast_charged_attack,2),
                                         (skirk.cast_flash_normal_attack_4,2),(skirk.cast_flash_charged_attack,3)])
def test_multi_hit_counts(factory,count):
    state = SkirkState(stance='flash', subtlety=45) if 'flash' in factory.__name__ else SkirkState()
    assert len(calculate_action(request(factory(), state=state)).damages) == count


@pytest.mark.parametrize('cons,amount', [(0,45),(2,55),(6,55)])
def test_skill_and_hold_have_no_initial_damage_and_keep_input(cons, amount):
    req = request(cons=cons)
    before = copy.deepcopy(req)
    result = calculate_action(req)
    assert req == before and result == calculate_action(req)
    assert result.damages == []
    assert result.character_states[ID].subtlety == amount
    assert result.character_states[ID].stance == 'flash'
    held = calculate_action(request(skirk.cast_hold_skill(), cons=cons))
    assert held.damages == [] and held.character_states[ID].stance == 'hold'


@pytest.mark.parametrize('cons,points,extra', [(0,50,0),(0,61,11),(0,62,12),(0,100,12),(2,72,22),(2,100,22)])
def test_ruin_each_hit_resource_bonus(cons, points, extra):
    req = request(skirk.cast_burst_ruin(), cons=cons, state=SkirkState(subtlety=points))
    result = calculate_action(req)
    assert len(result.damages) == 6 and result.character_states[ID].subtlety == 0
    for hit in result.damages:
        b = hit.breakdown
        assert b.resource_multiplier == pytest.approx(extra * parameter('combat3','param3',10))
        assert hit.non_critical == pytest.approx(b.scaling_stat_value * (b.skill_multiplier + b.resource_multiplier) * b.damage_bonus_multiplier * b.defense_multiplier * b.resistance_multiplier)
    req.hit=False
    result = calculate_action(req)
    assert not result.damages and result.character_states[ID].subtlety == 0


def test_resource_and_stance_rejections():
    with pytest.raises(ValueError, match='50'):
        calculate_action(request(skirk.cast_burst_ruin(), state=SkirkState(subtlety=49)))
    with pytest.raises(ValueError, match='flash'):
        calculate_action(request(skirk.cast_flash_normal_attack_1()))
    with pytest.raises(ValueError, match='flash'):
        calculate_action(request(skirk.cast_burst_extinction()))


@pytest.mark.parametrize('rifts', range(4))
def test_extinction_establishes_wither_and_explicit_gate(rifts):
    req = request(skirk.cast_burst_extinction(), state=SkirkState(stance='flash',subtlety=45,void_rifts=rifts))
    result=calculate_action(req)
    assert result.damages == []
    state=result.character_states[ID]
    assert state.wither_remaining == 10 and state.wither_rifts == rifts
    assert state.subtlety == 45+8*rifts and state.void_rifts == 0
    req=apply_action_result(req,result)
    req.action=skirk.cast_flash_normal_attack_3()
    with pytest.raises(ValueError,match='wither_ready'):
        calculate_action(req)
    req.hit_contexts=[HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=True)}),HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=False)})]
    result=calculate_action(req)
    assert result.character_states[ID].wither_remaining == 9
    assert result.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1+parameter('combat3',f'param{4+rifts}',10))
    assert result.damages[1].breakdown.damage_bonus_multiplier == 1
    assert '凋尽' in result.buff_log[0] and '凋尽' not in result.buff_log[1]


def test_last_wither_charge_and_misses():
    req=request(skirk.cast_flash_normal_attack_3(),state=SkirkState(stance='flash',subtlety=1,wither_remaining=1))
    req.hit_contexts=[HitContext(hit=False, character_inputs={10000114: SkirkHitInputs(wither_ready=True)}),HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=True)})]
    result=calculate_action(req)
    assert len(result.damages)==1 and result.character_states[ID].wither_remaining==0
    req.hit_contexts=[HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=True)}),HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=True)})]
    result=calculate_action(req)
    assert result.damages[0].breakdown.damage_bonus_multiplier>1
    assert result.damages[1].breakdown.damage_bonus_multiplier==1


def test_crossing_sources_from_teammate_hits_refresh_without_duplicates():
    req=request(party=True)
    req=req.model_copy(update={'action':escoffier.cast_skill_tick(),'caster_index':1,'active_index':1})
    result=calculate_action(req)
    assert result.character_states[ID].crossing_sources==[10000112]
    next_req=apply_action_result(req,result)
    assert calculate_action(next_req).character_states[ID].crossing_sources==[10000112]
    assert any(e.duration==20 and e.target_id==10000112 for e in result.state_events)
    req.hit=False
    assert calculate_action(req).character_states[ID].crossing_sources==[]


@pytest.mark.parametrize('stacks,normal,burst,attack', [(0,1,1,0),(1,1.1,1.05,.1),(2,1.2,1.15,.2),(3,1.7,1.6,.4)])
def test_crossing_multiplier_and_c4_are_separate(stacks,normal,burst,attack):
    req=request(skirk.cast_flash_normal_attack_1(level_mode='final'),cons=4,party=True,
                state=SkirkState(stance='flash',subtlety=45,crossing_sources=[10000112,10000015,10000014][:stacks]))
    result=calculate_action(req).damages[0]
    assert result.breakdown.talent_multiplier==normal
    baseline=calculate_damage(SimulationRequest(character=req.party[0].character,skill=skirk.flash_normal_attack_1()))
    assert result.breakdown.scaling_stat_value==pytest.approx(baseline.breakdown.scaling_stat_value*(1+attack))
    req.character_states[ID]=SkirkState(subtlety=50,crossing_sources=req.character_states[ID].crossing_sources)
    req.action=skirk.cast_burst_ruin()
    assert calculate_action(req).damages[0].breakdown.talent_multiplier==burst


def test_escoffier_c2_addition_is_not_multiplied_by_skirk_a4():
    req=request(skirk.cast_flash_normal_attack_3(),party=True,state=SkirkState(stance='flash',subtlety=45,crossing_sources=[10000112,10000015,10000014]))
    req.party[1].constellation=2
    req.character_states[10000112]=EscoffierState(c2_stacks=1)
    result=calculate_action(req)
    first,second=result.damages
    a,b=first.breakdown,second.breakdown
    assert a.additive_base_damage>0 and b.additive_base_damage==0
    assert first.non_critical==pytest.approx((a.scaling_stat_value*a.skill_multiplier*1.7+a.additive_base_damage)*a.damage_bonus_multiplier*a.defense_multiplier*a.resistance_multiplier)
    assert result.character_states[10000112].c2_stacks==0


def test_c1_precedes_new_c2_and_followup_state_carry():
    req=request(skirk.cast_burst_extinction(),cons=2,state=SkirkState(stance='flash',subtlety=55,void_rifts=1))
    result=calculate_action(req)
    req=apply_action_result(req,result)
    assert req.character_states[ID].c2_active and len(result.followups)==1
    followup=make_followup_request(req,result.followups[0])
    hit=calculate_action(followup)
    base=calculate_damage(SimulationRequest(character=req.party[0].character,skill=skirk.c1_blade()))
    assert hit.damages[0].non_critical==pytest.approx(base.non_critical)
    assert not hit.followups
    req=apply_action_result(followup,hit)
    assert req.character_states[ID].c2_active  # phase override did not erase the persistent buff


def test_c6_normal_trigger_is_explicit_and_does_not_recurse():
    req=request(skirk.cast_flash_normal_attack_3(),cons=6,state=SkirkState(stance='flash',subtlety=55,c6_stacks=3))
    with pytest.raises(ValueError,match='c6_ready'):
        calculate_action(req)
    req.hit_contexts=[HitContext(character_inputs={10000114: SkirkHitInputs(c6_ready=True)}),HitContext(character_inputs={10000114: SkirkHitInputs(c6_ready=False)})]
    result=calculate_action(req)
    assert len(result.followups)==3 and result.character_states[ID].c6_stacks==2
    req=apply_action_result(req,result)
    for followup in result.followups:
        step=calculate_action(make_followup_request(req,followup))
        assert step.damages[0].breakdown.skill_multiplier==1.8 and not step.followups
        req=apply_action_result(req,step)
    assert req.character_states[ID].c6_stacks==2


def test_c6_burst_and_counter():
    req=request(skirk.cast_burst_ruin(),cons=6,state=SkirkState(subtlety=72,c6_stacks=3))
    result=calculate_action(req)
    assert len(result.followups)==3 and all(f.skill.damage_type=='burst' for f in result.followups)
    assert result.character_states[ID].c6_stacks==0
    req=request(skirk.receive_hit(),cons=6,state=SkirkState(stance='flash',subtlety=55,c6_stacks=2))
    req.incoming_damage=1000
    result=calculate_action(req)
    assert result.incoming_damage_after_reduction==200
    assert len(result.followups)==3 and all(f.skill.damage_type=='charged' for f in result.followups)
    assert result.character_states[ID].c6_stacks==1


def test_hold_absorption_and_end_stance():
    req=request(skirk.cast_hold_skill(),cons=6,state=SkirkState(void_rifts=3))
    result=calculate_action(req)
    assert result.character_states[ID].subtlety==79 and len(result.followups)==3
    req=apply_action_result(req,result)
    req,result=carry(req,skirk.end_stance())
    assert result.character_states[ID].subtlety==79
    req,result=carry(req,skirk.cast_skill())
    assert result.character_states[ID].subtlety==100
    req,result=carry(req,skirk.end_stance())
    assert result.character_states[ID].subtlety==0 and not result.character_states[ID].c2_active


def test_rift_generation_requires_confirmation_and_caps():
    req=request(skirk.record_rift(),state=SkirkState(void_rifts=3))
    with pytest.raises(ValueError,match='Confirm'):
        calculate_action(req)
    req.character_inputs={10000114: SkirkInputs(rift_created=True)}
    assert calculate_action(req).character_states[ID].void_rifts==3


def test_state_validation_and_default_silent(capsys):
    with pytest.raises(ValueError): SkirkState(subtlety=101)
    with pytest.raises(ValueError): SkirkState(crossing_sources=[10000015]*2)
    with pytest.raises(ValueError): SkirkState(wither_remaining=1)
    req=request(state=SkirkState(c6_stacks=1))
    with pytest.raises(ValueError,match='constellation'):
        calculate_action(req)
    result=calculate_action(request(skirk.cast_normal_attack_1()))
    assert result.buff_log and capsys.readouterr().out==''


def test_explicit_single_hits_allow_c6_wither_interleaving():
    state=SkirkState(stance='flash',subtlety=55,c6_stacks=1,wither_remaining=1)
    req=request(skirk.cast_flash_normal_attack_3(),cons=6,state=state)
    req.hit_contexts=[HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=False, c6_ready=True)}),HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=True, c6_ready=False)})]
    with pytest.raises(ValueError,match='single-hit'):
        calculate_action(req)
    req.action=skirk.cast_flash_normal_attack_3_hit_1()
    req.hit_contexts=req.hit_contexts[:1]
    result=calculate_action(req)
    assert result.character_states[ID].wither_remaining==1
    req=apply_action_result(req,result)
    for index,followup in enumerate(result.followups):
        pending=make_followup_request(req, followup, hit_context=HitContext(character_inputs={10000114: SkirkHitInputs(wither_ready=index == 0)}))
        step=calculate_action(pending)
        assert ('凋尽' in step.buff_log[0])==(index==0)
        req=apply_action_result(req,step)
    req.action=skirk.cast_flash_normal_attack_3_hit_2()
    assert '凋尽' not in calculate_action(req).buff_log[0]


def test_party_skill_bonus_does_not_accumulate_in_periodic_actions():
    req=request(party=True)
    req=req.model_copy(update={'action':escoffier.cast_skill(),'caster_index':1,'active_index':1})
    req.party[1].constellation=3
    result=calculate_action(req)
    periodic=result.periodic_effects[0]
    assert periodic.action.level==10
    req=apply_action_result(req,result)
    req.action=periodic.action
    first=calculate_action(req)
    assert first.damages[0].breakdown.effective_talent_level==14
    second=calculate_action(apply_action_result(req,first))
    assert second.damages[0].breakdown.effective_talent_level==14


def test_battle_starts_with_full_subtlety_unless_state_given():
    from gi_simulator import ActionCommand, BattleRequest, PartyMember, Rotation, Wait, load_character, simulate_battle

    def run(**kwargs):
        return simulate_battle(BattleRequest(party=[PartyMember(character=load_character('skirk'))], log_mode='full',
                                             rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=60)])],
                                             **kwargs))
    # 与默认满能量一致：蛇之狡谋从 100 开始，开场即可施放极恶技·灭（需要至少 50 点）。
    out = run()
    assert out.completed, out.error
    assert any(e.kind == 'resource' and e.details.get('reason') == 'initial' and e.details['value'] == 100
               for e in out.logs)
    # 用户提供的状态保持不变。
    failed = run(character_states={'skirk': {'subtlety': 0}})
    assert not failed.completed and '50' in failed.error
