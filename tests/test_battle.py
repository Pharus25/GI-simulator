import copy
import json
import pytest
from gi_simulator import (BattleRequest,simulate_battle,validate_battle,ActionCommand,ActionTiming,Combo,Wait,Rotation,
    PartyMember,load_character,Skill,Repeat,Swap)


def request(steps,**kwargs):
    return BattleRequest(party=[PartyMember(character=load_character('escoffier'))],rotations=[Rotation(steps=steps)],**kwargs)


def attack(**timing):
    return ActionCommand(action='normal_attack_3',timing=ActionTiming(**timing))


def hits(result):
    return [(e.frame,e.details['amount']) for e in result.logs if e.kind=='damage']


def test_single_action_and_no_input_mutation():
    r=request([attack(),Wait(frames=50)]);before=r.model_copy(deep=True)
    out=simulate_battle(r)
    assert out.completed,out.error
    assert [f for f,_ in hits(out)]==[27,40]
    assert out.total_damage==sum(d for _,d in hits(out))
    assert r==before


def test_combo_matches_explicit_and_padding_does_not_scale_hits():
    steps=[attack(),Wait(frames=20)]
    manual=simulate_battle(request(steps))
    combo=simulate_battle(request([Combo(name='two',steps=steps,total_frames=100)]))
    assert manual.completed and combo.completed
    assert hits(manual)==hits(combo)
    assert combo.duration_frames==100


def test_instance_override_isolated():
    template=Combo(name='two',steps=[attack()],overrides={0:ActionTiming(hit_frames=[10,20])})
    r=request([Combo(name='two',overrides={0:ActionTiming(hit_frames=[30,40])}),Combo(name='two')],combos={'two':template})
    out=simulate_battle(r)
    assert out.completed,out.error
    assert [f for f,_ in hits(out)]==[30,40,72,82]
    assert template.overrides[0].hit_frames==[10,20]


def test_priority_and_hit_validation():
    r=request([Combo(name='x',steps=[attack(hit_frames=[8,9])],overrides={0:ActionTiming(hit_frames=[5,6])})],
              timing_profile={'escoffier.normal_attack_3':ActionTiming(hit_frames=[1,2])})
    assert [f for f,_ in hits(simulate_battle(r))]==[8,9]
    out=simulate_battle(request([attack(hit_frames=[1])]))
    assert not out.completed and 'exactly 2' in out.error


@pytest.mark.parametrize('steps,text',[
    ([Combo(name='short',steps=[attack()],total_frames=1)],'total_frames'),
    ([attack(),ActionCommand(action='normal_attack_1',start_frame=1)],'precedes'),
    ([Combo(name='cycle')],'cyclic'),
    ([Combo(name='missing')],'unknown combo'),
])
def test_invalid_schedule(steps,text):
    r=request(steps,combos={'cycle':Combo(name='cycle',steps=[Combo(name='cycle')])} if text=='cyclic' else {})
    errors=validate_battle(r)
    assert errors and text.lower() in errors[0].lower()
    out=simulate_battle(r)
    assert 'rotations/' not in out.model_dump_json()


def test_persistent_hits_cross_combo_boundary_and_final_stop():
    steps=[Combo(name='late',steps=[attack(duration_frames=10,hit_frames=[20,30],persist_hits=True)],total_frames=15),Wait(frames=20)]
    out=simulate_battle(request(steps));assert out.completed,out.error
    assert [f for f,_ in hits(out)]==[20,30]
    stopped=simulate_battle(request(steps[:1]))
    assert stopped.total_damage==0 and stopped.duration_frames==15


def test_cancel_future_hits():
    out=simulate_battle(request([attack(duration_frames=10,hit_frames=[5,30],persist_hits=False,transition_frames={"dash":10}),
                                 ActionCommand(action='dash'),Wait(frames=40)]))
    assert out.completed,out.error
    assert len(hits(out))==1
    cancelled = [e for e in out.logs if e.kind == 'action_cancel']
    assert cancelled and all('source' not in e.details for e in cancelled)
    assert 'rotations/' not in out.model_dump_json()


def test_seed_and_logging_do_not_change_damage():
    r=request([Repeat(count=5,steps=[attack()])]);r2=r.model_copy(deep=True);r2.detailed_log=False
    a,b=simulate_battle(r),simulate_battle(r2)
    assert a.completed and b.completed
    assert a.total_damage==b.total_damage and a.final_state==b.final_state
    assert not b.logs


@pytest.mark.parametrize('cons',range(7))
def test_team_two_rounds(cons):
    party=[dict(character=key,constellation=cons) for key in ['furina','escoffier','vodyanitsa','skirk']]
    steps=[]
    for key in ['furina','escoffier','vodyanitsa']:
        steps.extend([dict(kind='swap',actor=key),dict(kind='action',action='skill')])
    steps.extend([dict(kind='swap',actor='skirk'),dict(kind='action',action='skill'),
                  dict(kind='action',action='burst'),dict(kind='repeat',count=4,steps=[dict(kind='action',action='normal')]),
                  dict(kind='wait',frames=1600)])
    r=BattleRequest(party=party,rotations=[dict(steps=steps,repeat=2)])
    out=simulate_battle(r)
    assert out.completed,(out.error_path,out.error)
    assert len(out.rotations)==2
    assert sum(r['total_damage'] for r in out.rotations)==pytest.approx(out.total_damage)
    assert len(out.damage_by_character)==4


def test_cooldown_fails_at_instruction():
    out=simulate_battle(request([ActionCommand(action='skill'),ActionCommand(action='skill')]))
    assert not out.completed and 'cooldown' in out.error
    assert out.error_path.endswith('/1')
    assert sum(r['total_damage'] for r in out.rotations)==out.total_damage


def test_json_roundtrip():
    from gi_simulator import Buff
    r=request([ActionCommand(action=Skill(name='custom',multiplier=123,element='cryo'),timing=ActionTiming(duration_frames=40,hit_frames=[20]))])
    r.party[0].buffs.append(Buff(name='bonus',crit_rate=50,elemental_damage_bonus={'cryo':20}))
    reloaded=BattleRequest.model_validate_json(r.model_dump_json())
    a,b=simulate_battle(r),simulate_battle(reloaded)
    assert a.model_dump()==b.model_dump()
    data = json.loads(a.model_dump_json())
    assert 'error_path' not in data
    assert all('path' not in entry for entry in data['logs'])


def test_fractional_period_has_no_drift_and_expected_count():
    out=simulate_battle(request([ActionCommand(action='skill'),Wait(frames=1400)]))
    ticks=[e.frame for e in out.logs if e.kind=='damage' and e.details.get('action')=='skill_tick']
    import math
    # 每次冻霜芭菲在跳动后 5 帧命中（gcsim 的飞行时间）。
    assert ticks==[math.ceil(148+58.5*n)+5 for n in range(21)]


def test_background_interleaves_multihit():
    out=simulate_battle(request([ActionCommand(action='skill'),attack(hit_frames=[100,200],duration_frames=220)]))
    damage=[e for e in out.logs if e.kind=='damage']
    own=[e.frame for e in damage if e.details['action']=='normal_attack_3']
    background=[e.frame for e in damage if e.details['action']=='skill_tick']
    assert own[0]<background[0]<own[1]


def test_skill_replacement_cancels_previous_periods():
    out=simulate_battle(request([ActionCommand(action='skill'),Wait(frames=900),ActionCommand(action='skill'),Wait(frames=500)]))
    assert out.completed,out.error
    casts=[e.frame for e in out.logs if e.kind=='action_start' and e.details['action']=='skill']
    ticks=[e.frame for e in out.logs if e.kind=='damage' and e.details['action']=='skill_tick']
    assert all(f<casts[1] or f>=casts[1]+148 for f in ticks)


def test_burst_energy_and_recovery_count():
    out=simulate_battle(request([ActionCommand(action='burst'),Wait(frames=1000)]))
    assert out.completed,out.error
    assert sum(e.kind=='healing' and e.path=='rotations/0[0]/0' and e.frame>=157 for e in out.logs)==9
    assert out.final_state['equipment']['10000112']['energy']==0


def test_pickup_uses_front_character_at_pickup():
    r=BattleRequest(party=[dict(character='escoffier'),dict(character='skirk'),dict(character='furina')],
        equipment_states={'escoffier':dict(energy=0),'furina':dict(energy=0)},
        rotations=[Rotation(steps=[ActionCommand(action='skill'),Swap(actor='furina'),Wait(frames=120)])])
    out=simulate_battle(r);assert out.completed,out.error
    pickup=next(e for e in out.logs if e.kind=='particles_pickup')
    assert pickup.details['active']==10000089
    assert out.final_state['equipment']['10000089']['energy']==pytest.approx(4)
    assert out.final_state['equipment']['10000112']['energy']==pytest.approx(8.4)


def test_furina_c4_energy_once_and_alignment_replacement():
    r=BattleRequest(party=[dict(character='furina',constellation=6)],equipment_states={'furina':dict(energy=0)},
        rotations=[Rotation(steps=[ActionCommand(action='skill'),Wait(frames=150),
            ActionCommand(action='charged_attack'),Wait(frames=300)])])
    out=simulate_battle(r);assert out.completed,out.error
    energy=[e for e in out.logs if e.kind=='energy' and e.details.get('already_applied')]
    assert len(energy)==2
    assert any(e.kind=='healing' for e in out.logs)
    aligned=next(e.frame for e in out.logs if e.kind=='state' and e.details['key']=='alignment')
    assert not any(e.kind=='damage' and e.details.get('action') in ('usher','crabaletta','chevalmarin') and e.frame>aligned for e in out.logs)


@pytest.mark.parametrize('immune',[False,True])
def test_freeze_rift_and_shatter(immune):
    steps=[]
    for element in ['hydro','cryo','none']:
        steps.append(ActionCommand(action=Skill(name=element,multiplier=100,element=element),
            timing=ActionTiming(duration_frames=20,hit_frames=[10],blunt=element=='none')))
    r=BattleRequest(party=[dict(character='skirk')],rotations=[Rotation(steps=steps)],freeze_immune=immune)
    out=simulate_battle(r);assert out.completed,out.error
    assert any(e.kind=='reaction' and e.details['reaction']=='freeze' for e in out.logs)
    assert ('shatter' in out.damage_by_skill)==(not immune)
    assert out.final_state['characters']['10000114']['void_rifts']==1


@pytest.mark.parametrize('mastery,base_damage', [(0, 4340.5605), (200, 10654.103045454545)])
@pytest.mark.parametrize('resistance,shred,physical_shred,multiplier', [
    (0, 0, 0, 1), (10, 0, 0, .9), (80, 0, 0, 1 / 4.2),
    (40, 10, 10, .8), (10, 20, 10, 1.1),
])
def test_shatter_damage_with_mastery_resistance_and_shred(
    mastery, base_damage, resistance, shred, physical_shred, multiplier,
):
    from gi_simulator import Buff, Enemy
    from gi_simulator.battle.runtime import Battle

    steps = [ActionCommand(
        action=Skill(name=element, multiplier=100, element=element),
        timing=ActionTiming(duration_frames=20, hit_frames=[10], blunt=element == 'none'),
    ) for element in ['hydro', 'cryo', 'none']]
    member = PartyMember(character=load_character('skirk', level=90), constellation=0,
                         buffs=[Buff(name='Mastery', elemental_mastery=mastery)])
    battle = Battle(BattleRequest(party=[member], rotations=[Rotation(steps=steps)],
                                 enemy=Enemy(resistance=resistance)))
    # BattleRequest has no initial enemy-buff input; seed the runtime state directly.
    battle.world.enemy_buffs.append(Buff(name='Shred', resistance_shred=shred,
                                       elemental_resistance_shred={'none': physical_shred}))
    out = battle.run()
    assert out.completed, out.error
    assert out.damage_by_skill['shatter'] == pytest.approx(base_damage * multiplier)
    damage = [entry for entry in out.logs
              if entry.kind == 'damage' and entry.details['skill'] == 'shatter']
    assert len(damage) == 1
    assert damage[0].details['critical'] is False


def test_low_energy_stops_and_reports():
    r=request([ActionCommand(action='burst')],equipment_states={'escoffier':dict(energy=59)})
    out=simulate_battle(r)
    assert not out.completed and 'needs 60' in out.error
    assert out.total_damage==0


def test_attack_speed_does_not_rescale_overrides():
    r=request([ActionCommand(action='normal_attack_1',timing=ActionTiming(transition_frames={'normal':50},hit_frames=[12])),
               ActionCommand(action='normal_attack_1')],attack_speed={'escoffier':.6})
    out=simulate_battle(r);assert out.completed,out.error
    assert [f for f,_ in hits(out)]==[12,57]
    assert out.duration_frames==65  # 50 + (22 - int(.35*22))


def test_attack_speed_cancel_not_before_can_queue_after():
    # gcsim CanQueueAfter：攻速缩短的衔接帧不早于该段最后命中帧（爱可菲一段 7 帧命中，技能取消 7 → 5 被抬回 7）。
    r=request([ActionCommand(action='normal_attack_1'),ActionCommand(action='skill')],attack_speed={'escoffier':.6})
    out=simulate_battle(r);assert out.completed,out.error
    assert [(e.frame,e.details['action']) for e in out.logs if e.kind=='action_start'][1]==(7,'skill')


def test_attack_speed_floor_uses_release_frame_for_ranged_normals():
    from gi_simulator.battle.timing import attack_speed_adjust
    # 弓 / 法器的命中帧含飞行时间，下限取出手帧（缩短前最早的衔接帧）。
    timing=ActionTiming(duration_frames=40,transition_frames={'normal':30,'swap':14},hit_frames=[24])
    origins={'duration_frames':'builtin','transition_frames.normal':'builtin','transition_frames.swap':'builtin'}
    attack_speed_adjust(timing,origins,.6)
    assert (timing.duration_frames,timing.transition_frames)==(26,{'normal':20,'swap':14})


def equipment_set(key):
    from gi_simulator import artifacts_from_stats
    return artifacts_from_stats(main_stats=dict(sands='hp_percent',goblet='hp_percent',circlet='crit_rate'),
        substats={'energy_recharge':200},sets={key:4})


@pytest.mark.parametrize('weapon,artifact,actor',[
    ('symphonistofscents','tenacityofthemillelith','escoffier'),
    ('splendoroftranquilwaters','goldentroupe','furina'),
    ('favoniussword','scrolloftheheroofcindercity','furina'),
    ('azurelight','finaleofthedeepgalleries','skirk'),
    ('thrillingtalesofdragonslayers','tenacityofthemillelith','vodyanitsa'),
])
def test_equipment_timed_triggers_and_expiry(weapon,artifact,actor):
    from gi_simulator import load_weapon,Buff
    member=PartyMember(character=load_character(actor),constellation=6,weapon=load_weapon(weapon,refinement=5),artifacts=equipment_set(artifact),
                       buffs=[Buff(name='guaranteed crit',crit_rate=100)])
    partner='furina' if actor!='furina' else 'escoffier'
    steps=[ActionCommand(action='skill')]
    if actor=='escoffier':steps.append(ActionCommand(action='burst'))
    steps.extend([ActionCommand(action='normal'),Swap(actor=partner),ActionCommand(action='skill'),Wait(frames=2000)])
    r=BattleRequest(party=[member,dict(character=partner)],rotations=[Rotation(steps=steps)])
    out=simulate_battle(r)
    assert out.completed,(out.error_path,out.error)
    assert any(e.kind in ('state','buff') and (weapon.split('of')[0] in str(e.details) or artifact in str(e.details) or 'thrilling_tales' in str(e.details)) for e in out.logs) or weapon=='favoniussword'
    assert any(e.kind=='state_expire' or (e.kind=='buff' and e.details.get('operation')=='expire') for e in out.logs)


def test_high_constellation_followups_interleave_and_limit():
    r=BattleRequest(party=[dict(character='skirk',constellation=6)],
        character_states={'skirk':dict(void_rifts=3)},
        rotations=[Rotation(steps=[ActionCommand(action='skill'),ActionCommand(action='burst'),
            ActionCommand(action='normal_attack_3'),Wait(frames=20)])])
    out=simulate_battle(r);assert out.completed,out.error
    followups=[e for e in out.logs if e.kind=='damage' and e.details.get('action')=='c6_normal']
    assert len(followups)==3
    primary=[e.frame for e in out.logs if e.kind=='damage' and e.details.get('action')=='flash_normal_attack_3']
    assert all(primary[0]<e.frame<primary[1] for e in followups)
    assert out.final_state['characters']['10000114']['c6_stacks']==2


def test_c6_incoming_hit_and_hold_burst():
    r=BattleRequest(party=[dict(character='skirk',constellation=6)],
        character_states={'skirk':dict(void_rifts=3)},rotations=[Rotation(steps=[ActionCommand(action='skill'),
        ActionCommand(action='burst'),ActionCommand(action='receive_hit',incoming_damage=1000),Wait(frames=20)])])
    out=simulate_battle(r);assert out.completed,out.error
    assert len([e for e in out.logs if e.kind=='damage' and e.details.get('action')=='c6_counter'])==3
    health=out.final_state['health']['10000114']
    assert health['maximum']-health['current']==pytest.approx(200)
    r.rotations=[Rotation(steps=[ActionCommand(action='skill_hold'),ActionCommand(action='burst'),Wait(frames=40)])]
    out=simulate_battle(r);assert out.completed,out.error
    assert len([e for e in out.logs if e.kind=='damage' and e.details.get('action')=='burst_ruin'])==6
    assert len([e for e in out.logs if e.kind=='damage' and e.details.get('action')=='c6_burst'])==3


def test_escoffier_c4_and_c6_counts():
    from gi_simulator import Buff
    r=BattleRequest(party=[PartyMember(character=load_character('escoffier'),constellation=6,buffs=[Buff(name='crit',crit_rate=100)])],
        rotations=[Rotation(steps=[ActionCommand(action='skill'),ActionCommand(action='burst'),Repeat(count=20,steps=[ActionCommand(action='normal')]),Wait(frames=1200)])])
    out=simulate_battle(r);assert out.completed,out.error
    assert len([e for e in out.logs if e.kind=='energy' and e.details.get('reason')=='爱可菲四命'])==7
    assert len([e for e in out.logs if e.kind=='damage' and e.details.get('action')=='c6_followup'])==6


def test_same_frame_expiry_precedes_instruction_and_refresh_invalidates_old():
    from gi_simulator.battle.runtime import Battle
    from gi_simulator import AppliedEffect,Buff
    battle=Battle(request([Wait(frames=1)]))
    effect=AppliedEffect(source_id='escoffier',effect_id='test',target='member',target_index=0,duration=1,buff=Buff(name='test',attack_percent=50))
    battle.apply_effect(effect);battle.advance(30);battle.apply_effect(effect);battle.advance(60)
    assert any(isinstance(e,AppliedEffect) for e in battle.world.party[0].buffs)
    battle.advance(90)
    assert not any(isinstance(e,AppliedEffect) for e in battle.world.party[0].buffs)


def test_independent_skirk_stack_expiry():
    from gi_simulator.battle.runtime import Battle
    from gi_simulator import StateEvent
    battle=Battle(BattleRequest(party=[dict(character='skirk',constellation=6)],rotations=[Rotation(steps=[Wait(frames=1)])]))
    state=battle.world.character_states[10000114]
    state.c6_stacks=1
    battle.state_event(StateEvent(source_id='skirk',key='c6_stacks',operation='refresh',amount=1,duration=15))
    battle.advance(100);state.c6_stacks=2
    battle.state_event(StateEvent(source_id='skirk',key='c6_stacks',operation='refresh',amount=1,duration=15))
    battle.advance(900);assert state.c6_stacks==1
    battle.advance(1000);assert state.c6_stacks==0


def test_vodyanitsa_external_events_and_layers():
    from gi_simulator import ScheduledEvent,VortexEvent,StellarDamageEvent,NightsoulBurstEvent
    r=BattleRequest(party=[dict(character='vodyanitsa',constellation=6)],rotations=[Rotation(steps=[ActionCommand(action='skill'),Wait(frames=1900)])],
        external_events=[ScheduledEvent(frame=60,event=VortexEvent(kind='starlight_created',source_id='vodyanitsa')),
            ScheduledEvent(frame=100,event=StellarDamageEvent(source_id='vodyanitsa',base_damage=100)),
            ScheduledEvent(frame=120,event=VortexEvent(kind='vortex_detonated',source_id='vodyanitsa')),
            ScheduledEvent(frame=140,event=NightsoulBurstEvent(source_id='vodyanitsa'))])
    out=simulate_battle(r);assert out.completed,out.error
    assert any(e.kind=='mechanism_report' for e in out.logs)
    layers=[e for e in out.logs if e.kind=='state' and e.details['key'].startswith('vodyanitsa.c4.')]
    assert layers
    assert out.final_state['characters'][str(r.party[0].character.id)]['c4_layers']==[]


def test_furina_c6_extension_preserves_next_tick_after_previous_last():
    r=BattleRequest(party=[dict(character='furina',constellation=6)],rotations=[Rotation(steps=[ActionCommand(action='skill'),
        ActionCommand(action='normal_attack_1'),Wait(frames=110),ActionCommand(action='normal_attack_1'),Wait(frames=350)])])
    out=simulate_battle(r);assert out.completed,out.error
    ticks=[e.frame for e in out.logs if e.kind=='action_start' and e.details['action']=='c6_healing_tick']
    assert len(ticks)>=5
    assert all(b-a==60 for a,b in zip(ticks,ticks[1:]))


def test_background_followups_do_not_reset_normal_chain():
    r=BattleRequest(party=[dict(character='escoffier',constellation=6)],rotations=[Rotation(steps=[ActionCommand(action='skill'),
        Repeat(count=3,steps=[ActionCommand(action='normal')])])])
    out=simulate_battle(r);assert out.completed,out.error
    actions=[e.details['action'] for e in out.logs if e.kind=='action_start' and not e.details['background']]
    assert actions==['skill','normal_attack_1','normal_attack_2','normal_attack_3']
    r.rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'),ActionCommand(action='normal')])]
    out=simulate_battle(r);assert out.completed,out.error
    assert [e.details['action'] for e in out.logs if e.kind=='action_start']==['normal_attack_1','normal_attack_2']


def test_wait_only_combo_conflict_reports_without_crashing():
    out=simulate_battle(request([Combo(name='wait',steps=[Wait(frames=20)],total_frames=10)]))
    assert not out.completed and 'total_frames' in out.error
    assert out.error_path == 'rotations/0[0]/0:wait/0'
    assert 'rotations/' not in out.model_dump_json()


def test_named_profile_and_swap_cancellation():
    r=BattleRequest(party=[dict(character='escoffier'),dict(character='furina')],profile='custom',
        timing_profiles={'custom':{'escoffier.normal_attack_3':ActionTiming(duration_frames=50,hit_frames=[5,40],transition_frames={'swap':10},persist_hits=False)}},
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_3'),Swap(actor='furina'),Wait(frames=50)])])
    out=simulate_battle(r);assert out.completed,out.error
    assert len(hits(out))==1
    cancelled = [e for e in out.logs if e.kind == 'action_cancel']
    assert cancelled and all('source' not in e.details for e in cancelled)
    assert 'rotations/' not in out.model_dump_json()


def test_action_caster_validation_remains_enforced():
    from gi_simulator.skills.furina.actions import action
    r=BattleRequest(party=[dict(character='skirk'),dict(character='furina')],rotations=[Rotation(steps=[ActionCommand(action=action('skill'))])])
    out=simulate_battle(r)
    assert not out.completed and 'caster' in out.error
    assert out.total_damage==0


def test_escoffier_skill_summons_arkhe_once_per_interval():
    r=request([ActionCommand(action='skill'),Wait(frames=60)])
    out=simulate_battle(r);assert out.completed,out.error
    arkhe=[e for e in out.logs if e.kind=='damage' and e.details.get('action')=='arkhe']
    assert [e.frame for e in arkhe]==[83]


def test_battle_swap_cooldown_waits_sixty_frames():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('nahida')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[Swap(actor='xingqiu'), Swap(actor='nahida'), Wait(frames=1)])], log_mode='full'))
    assert out.completed, out.error
    swaps = [e.frame for e in out.logs if e.kind == 'swap']
    waits = [e for e in out.logs if e.kind == 'swap_wait']
    assert len(swaps) == 2 and waits and swaps[1] - swaps[0] == 60 + 12


def test_skirk_cancelled_attacks_keep_queued_hits():
    """gcsim 在出手时排入命中，闪避取消后七相一闪重击三段仍结算（取消点 27 帧早于首段 28 帧）。"""
    r=BattleRequest(party=[dict(character='skirk')],rotations=[Rotation(steps=[ActionCommand(action='skill'),
        ActionCommand(action='charged_attack'),ActionCommand(action='dash'),Wait(frames=60)])])
    out=simulate_battle(r);assert out.completed,out.error
    dash=next(e.frame for e in out.logs if e.kind=='action_start' and e.details['action']=='dash')
    charged=[e.frame for e in out.logs if e.kind=='damage' and e.details['action']=='flash_charged_attack']
    assert len(charged)==3 and min(charged)>dash
    assert not any(e.kind=='action_cancel' for e in out.logs)


def test_attack_speed_cancel_keeps_queued_normal_hits():
    """gcsim 攻速只缩短取消帧（frames.AtkSpdAdjust），命中已在出手时排入；下一动作还要等 CanQueueAfter（最后命中帧）：
    行秋五段 30% 攻速闪避 39 → 32 帧被抬回次段命中的 39 帧，两段命中都保留。"""
    r=BattleRequest(party=[dict(character='xingqiu')],attack_speed={'xingqiu':.3},
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_5'),ActionCommand(action='dash'),Wait(frames=60)])])
    out=simulate_battle(r);assert out.completed,out.error
    dash=next(e.frame for e in out.logs if e.kind=='action_start' and e.details['action']=='dash')
    normal=[e.frame for e in out.logs if e.kind=='damage' and e.details['action']=='normal_attack_5']
    assert dash==39 and normal==[18,39]
    assert not any(e.kind=='action_cancel' for e in out.logs)
