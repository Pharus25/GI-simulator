"""按帧战斗与 gcsim 对照后修正的时序：切人耗时、冻霜芭菲飞行、芙宁娜沙龙扣血与气氛值、停不了的圆舞。"""
from gi_simulator import ActionCommand, BattleRequest, PartyMember, Rotation, Swap, Wait, load_character, simulate_battle

FURINA, ESCOFFIER, SKIRK, CITLALI = 10000089, 10000112, 10000114, 10000107


def battle(members, steps, **options):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(key)) for key in members],
        rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', **options))


def act(action, actor=None):
    return ActionCommand(action=action, actor=actor)


def test_previous_member_stays_active_during_swap_delay():
    out = battle(['furina', 'escoffier'], [act('skill'), Swap(actor='escoffier'), act('skill')])
    assert out.completed, out.error
    swap = next(e for e in out.logs if e.kind == 'swap')
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ESCOFFIER)
    # 切人耗时 12 帧结束时才换人，新角色在同一帧开始行动。
    assert swap.frame == start
    skill_end = next(e.frame for e in out.logs if e.kind == 'action_end' and e.actor == FURINA)
    assert swap.frame - skill_end == 12


def test_frosty_parfait_lands_five_frames_after_each_tick():
    out = battle(['escoffier'], [act('skill'), Wait(frames=300)])
    ticks = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill_tick']
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'skill_tick']
    assert hits == [t + 5 for t in ticks[:len(hits)]] and hits


def salon(out, key):
    return [e.frame for e in out.logs if e.kind == 'action_start' and e.details.get('action') == key]


def test_salon_drains_at_launch_and_skips_bursting_active_member():
    out = battle(['furina', 'escoffier', 'skirk', 'citlali'], [act('skill'), act('burst'), Wait(frames=200)])
    assert out.completed, out.error
    launches = salon(out, 'chevalmarin')
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'chevalmarin']
    assert hits[0] - launches[0] == 20
    drains = [e for e in out.logs if e.kind == 'health' and e.details['reason'] == 'drain']
    first = [e.details['target_id'] for e in drains if e.frame == launches[0]]
    # 首次发动时芙宁娜正在施放元素爆发：她不扣血，其余三人扣血。
    assert sorted(first) == sorted([ESCOFFIER, SKIRK, CITLALI])


def test_fanfare_gains_are_delayed_and_batched():
    out = battle(['furina', 'escoffier', 'skirk', 'citlali'], [act('skill'), act('burst'), Wait(frames=400)])
    drains = sorted({e.frame for e in out.logs if e.kind == 'health' and e.details['reason'] == 'drain'})
    gains = sorted({e.frame for e in out.logs if e.kind == 'mechanism'
                    and e.details['trace']['mechanism_id'] == 'character:furina.fanfare_gain'
                    and e.details['trace']['status'] == 'triggered'})
    window = [f for f in drains if f > 164]  # 普世欢腾在爆发命中（第 164 帧左右）后开启
    assert gains and gains[0] == window[0] + 6
    # 每次结算都在某次扣血的 6 帧之后，或在前一个合并窗口结束时。
    assert all(any(g - d in (6,) or 0 < g - d <= 35 for d in window) for g in gains)


def test_endless_waltz_keeps_two_second_cadence_while_refreshed():
    out = battle(['escoffier', 'furina'], [act('skill'), act('burst'), Swap(actor='furina'), act('skill'),
                                           Swap(actor='escoffier'), Wait(frames=900)])
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'passive_tick']
    assert len(starts) >= 2 and all(b - a == 120 for a, b in zip(starts, starts[1:]))


def test_frozen_enemy_counts_as_cryo_for_absorption():
    from types import SimpleNamespace
    from gi_simulator.battle.context import BattleContext
    battle = SimpleNamespace(elements=SimpleNamespace(aura_names=lambda: ['frozen']))
    assert BattleContext(battle, 1, 'character').absorbable_elements == {'frozen', 'cryo'}
    battle.elements.aura_names = lambda: ['hydro']
    assert BattleContext(battle, 1, 'character').absorbable_elements == {'hydro'}


def test_kazuha_field_ticks_are_snapshotted():
    out = battle(['kaedeharakazuha'], [act('burst'), Wait(frames=700)])
    assert out.completed, out.error
    snapshots = [e for e in out.logs if e.kind == 'stat_snapshot' and e.details.get('effect') == 'kazuha.field']
    assert [e.frame for e in snapshots] == [81]


def test_live_mechanisms_stay_dynamic_in_any_snapshot():
    from gi_simulator.catalog.mechanisms import live_mechanism_ids
    assert {'character:shenhe.a4_press', 'character:shenhe.a4_hold', 'character:furina.fanfare',
            'weapon:starcallerswatch.mirror_bonus'} <= live_mechanism_ids()
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(k)) for k in ('shenhe', 'kamisatoayaka')],
        equipment_states={'kamisatoayaka': {'energy': 80}},
        rotations=[Rotation(steps=[act('skill'), Swap(actor='kamisatoayaka'), Wait(frames=330), act('burst'),
                                   Wait(frames=500)])],
        log_mode='full', damage_mode='expected'))
    assert out.completed, out.error
    cuts = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '神里流·霜灭 · 切割伤害']
    names = [{u['name'] for u in e.details['buff_usages']} for e in cuts]
    # 申鹤点按的突破四增伤持续 10 秒：在其结束后的切割不再享受（尽管切割锁定了面板）。
    assert '缚灵通真法印·点按' in names[0] and '缚灵通真法印·点按' not in names[-1]


def test_pyronado_snapshots_at_frame_56_and_sucrose_field_at_cast():
    out = battle(['xiangling', 'sucrose'], [act('burst'), Swap(actor='sucrose'), act('burst'), Wait(frames=200)],
                 equipment_states={'xiangling': {'energy': 80}, 'sucrose': {'energy': 80}})
    assert out.completed, out.error
    casts = {e.actor: e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst'}
    snaps = {e.details['effect']: e.frame for e in out.logs if e.kind == 'stat_snapshot'}
    assert snaps['xiangling.pyronado'] == casts[10000023] + 56
    assert snaps['sucrose.field'] == casts[10000043]


def test_bennett_c6_infuses_melee_members_in_field():
    from gi_simulator import BattleRequest as Request
    out = simulate_battle(Request(
        party=[PartyMember(character=load_character('bennett'), constellation=6),
               PartyMember(character=load_character('xingqiu')),
               PartyMember(character=load_character('sangonomiyakokomi'))],
        equipment_states={'bennett': {'energy': 60}},
        rotations=[Rotation(steps=[act('burst'), act('normal'), Swap(actor='xingqiu'), Wait(frames=60), act('normal'),
                                   Swap(actor='sangonomiyakokomi'), Wait(frames=60), act('normal')])],
        log_mode='full', damage_mode='expected'))
    assert out.completed, out.error
    normals = {e.actor: e.details['element'] for e in out.logs if e.kind == 'damage' and 'normal' in e.details['action']}
    # 单手剑的班尼特与行秋获得火元素附魔；法器角色心海保持自身的水元素伤害。
    assert normals == {10000032: 'pyro', 10000025: 'pyro', 10000054: 'hydro'}


def test_coordinated_delay_data_covers_gcsim_start_delays():
    from gi_simulator.battle.timing import load_battle_timings
    delays = load_battle_timings().coordinated_delays
    assert delays['kamisatoayaka']['xingqiu'] == 7 and delays['skirk']['xingqiu'] == 12
    assert delays['yelan'] == {'xingqiu': 9, 'yelan': 6}


def test_sucrose_rite_applies_to_its_own_skill_hit():
    from gi_simulator import ActionRequest, calculate_action
    from gi_simulator.skills.sucrose import actions as sucrose
    request = ActionRequest(action=sucrose.cast_skill(), party=[
        PartyMember(character=load_character('sucrose')), PartyMember(character=load_character('varka'))])
    result = calculate_action(request)
    names = {u.name for u in result.damages[0].buff_usages}
    # 魔导·秘仪在施放时立即生效（gcsim 为攻击修正），本次战技命中即享受。
    assert '魔导·秘仪·元素战技' in names


def test_furina_burst_hit_benefits_from_c1_initial_fanfare():
    out = battle(['furina', 'escoffier'], [act('burst'), Wait(frames=60)])
    c1 = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('furina'), constellation=1),
               PartyMember(character=load_character('escoffier'))],
        rotations=[Rotation(steps=[act('burst'), Wait(frames=60)])], log_mode='full', damage_mode='expected'))
    def burst_hit(result):
        return next(e for e in result.logs if e.kind == 'damage' and e.details['action'] == 'burst')
    plain, boosted = burst_hit(out), burst_hit(c1)
    assert plain.frame == boosted.frame == 98
    assert '普世欢腾' in {u['name'] for u in boosted.details['buff_usages']}
    assert boosted.details['amount'] > plain.details['amount']


def test_yelan_a4_and_sucrose_rite_are_live():
    from gi_simulator.catalog.mechanisms import live_mechanism_ids
    assert {'character:yelan.a4_bonus', 'character:sucrose.rite'} <= live_mechanism_ids()


def _fischl_battle(steps, artifacts=None):
    from gi_simulator import artifacts_from_stats
    member = PartyMember(character=load_character('fischl'), artifacts=artifacts)
    return simulate_battle(BattleRequest(
        party=[member, *(PartyMember(character=load_character(k)) for k in ('raidenshogun', 'nahida'))],
        rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', seed=1))


def test_golden_troupe_reserve_bonus_is_live_under_snapshot():
    """奥兹锁面板，但黄金剧团的后台 / 登场两秒加成按命中时判断（gcsim 为命中时的攻击修正）。"""
    from gi_simulator import artifacts_from_stats
    troupe = artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus',
                                                  circlet='crit_damage'), substats={}, sets={'goldentroupe': 4})
    out = _fischl_battle([act('skill'), Swap(actor='raidenshogun'), Wait(frames=200), Swap(actor='fischl'),
                          Wait(frames=400)], troupe)
    assert out.completed, out.error
    ticks = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'oz_tick']
    names = [{u['name'] for u in e.details['buff_usages']} for e in ticks]
    assert '黄金剧团后台/登场2秒内' in names[0] and '黄金剧团后台/登场2秒内' not in names[-1]


def test_snapshotted_aggravate_reads_live_mastery():
    """锁面板命中的超激化加算按实时元素精通（gcsim 同）：锁定后获得的精通也计入加算。"""
    import pytest
    from gi_simulator import ActionRequest, Buff, calculate_action
    from gi_simulator.engine.reactions import additive_base_damage
    from gi_simulator.engine.snapshots import capture_stat_snapshot
    from gi_simulator.models.enums import Reaction
    from gi_simulator.skills.fischl import actions as fs
    from gi_simulator.skills.fischl.mechanics import initialize_state
    r = ActionRequest(action=fs.cast_oz_tick(), party=[PartyMember(character=load_character('fischl'))])
    initialize_state(r)
    frozen = capture_stat_snapshot(r, 0)
    r.party[0].buffs = [Buff(name='实时精通', elemental_mastery=200)]
    level = load_character('fischl').level
    for snapshot, mastery in ((frozen, 200), (None, 200)):
        hit = r.model_copy(update={'stat_snapshot': snapshot, 'reaction': Reaction.AGGRAVATE})
        additive = calculate_action(hit).damages[0].breakdown.additive_reaction_damage
        assert additive == pytest.approx(additive_base_damage(Reaction.AGGRAVATE, level, mastery, 0))


def test_kazuha_absorbs_inspiration_field_pyro_but_sucrose_does_not():
    # 鼓舞领域每次判定使当前场上角色附着火元素 126 帧；以角色为中心的千早振转化判定会吸收它（gcsim 同），
    # 敌人身上没有任何元素时也一样（美妙旅程未命中）；砂糖的大型风灵判定在敌人处，不吸收。
    miss = ActionCommand(action='burst', hit=False)
    out = battle(['bennett', 'kaedeharakazuha', 'sucrose'],
                 [miss, Swap(actor='kaedeharakazuha'), act('skill'), Wait(frames=60)],
                 equipment_states={'bennett': {'energy': 60}})
    assert out.completed, out.error
    assert any(e.kind == 'self_aura' and e.details['element'] == 'pyro' for e in out.logs)
    assert out.final_state['characters']['10000047']['skill_absorb'] == 'pyro'
    out = battle(['bennett', 'sucrose', 'kaedeharakazuha'],
                 [miss, Swap(actor='sucrose'), act('burst'), Wait(frames=120)],
                 equipment_states={'bennett': {'energy': 60}, 'sucrose': {'energy': 80}})
    assert out.completed, out.error
    assert out.final_state['characters']['10000043']['field_absorb'] is None
