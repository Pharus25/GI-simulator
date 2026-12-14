"""character travelerdendro: acceptance tests."""
from dataclasses import replace

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.battle.timing import resolve_timing
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.buffs import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.traveler_dendro import actions as td
from gi_simulator.skills.traveler_dendro.definition import CHARACTER_ID, DEFINITION
from gi_simulator.skills.traveler_dendro.models import TravelerDendroInputs, TravelerDendroState


def _traveler(*, ascension: int = 6, constellation: int = 0, variant: str | None = None,
              em_sub: float = 0.0, **member_kw) -> PartyMember:
    char = load_character('travelerdendro').model_copy(update={'ascension': ascension})
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
        substats={'elemental_mastery': em_sub},
    ) if em_sub else None
    return PartyMember(
        character=char,
        constellation=constellation,
        variant=variant,
        artifacts=artifacts,
        **member_kw,
    )


def test_registration_and_upstream_data():
    registration = character_registration('travelerdendro')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 80
    assert registration.constellation_id == 708
    assert registration.variants == ('lumine', 'aether')


def test_basic_attacks_variants_and_invalid_action():
    lumine_party = [_traveler()]
    aether_party = [_traveler(variant='aether')]

    ca_lumine = calculate_action(ActionRequest(action=DEFINITION.action('charged_attack', 10), party=lumine_party))
    ca_aether = calculate_action(ActionRequest(action=DEFINITION.action('charged_attack', 10), party=aether_party))
    assert len(ca_lumine.damages) == 2 and len(ca_aether.damages) == 2
    assert ca_lumine.damages[1].expected > ca_aether.damages[1].expected
    assert ca_aether.damages[1].expected / ca_lumine.damages[1].expected == pytest.approx(0.6072 / 0.7224, rel=1e-6)

    with pytest.raises(ValueError, match='Unknown Traveler \\(Dendro\\) action'):
        calculate_action(ActionRequest(action=DEFINITION.action('unknown_action', 10), party=lumine_party))


def test_lumine_vs_aether_skill_timings():
    t_lumine = resolve_timing('travelerdendro', 'skill', {}, variant='lumine')[0]
    t_aether = resolve_timing('travelerdendro', 'skill', {}, variant='aether')[0]
    assert t_lumine.duration_frames == 37 and t_lumine.hit_frames == [28]
    assert t_lumine.transition_frames['dash'] == 28 and t_lumine.transition_frames['swap'] == 35
    assert t_aether.duration_frames == 37 and t_aether.hit_frames == [28]
    assert t_aether.transition_frames['dash'] == 29 and t_aether.transition_frames['swap'] == 36


def test_explicit_immutability_and_state_roundtrip():
    party = [_traveler(constellation=6)]
    request = ActionRequest(
        action=td.cast_burst(),
        party=party,
        character_inputs={
            CHARACTER_ID: TravelerDendroInputs(transfig_element='hydro', lotuslight_stacks=4, on_field_in_lamp=True)
        },
    )
    snapshot = request.model_copy(deep=True)
    result = calculate_action(request)
    assert request.model_dump() == snapshot.model_dump()

    updated = apply_action_result(request, result)
    state = updated.character_states[CHARACTER_ID]
    assert state.lamp_active is True
    assert state.lamp_transfig == 'hydro'
    assert state.lotuslight_stacks == 9  # 4 + C4(5) = 9
    restored = TravelerDendroState.model_validate_json(state.model_dump_json())
    assert restored == state


def test_a1_a4_and_constellations_explicit():
    # C1 生效与不生效（C0 或未命中）
    c1_req = ActionRequest(
        action=td.cast_skill(),
        party=[_traveler(constellation=1)],
        character_inputs={CHARACTER_ID: TravelerDendroInputs(skill_hit=True)},
    )
    assert [e.amount for e in calculate_action(c1_req).energy_events] == [3.5]

    c0_req = ActionRequest(
        action=td.cast_skill(),
        party=[_traveler(constellation=0)],
        character_inputs={CHARACTER_ID: TravelerDendroInputs(skill_hit=True)},
    )
    assert calculate_action(c0_req).energy_events == []

    c1_miss_req = ActionRequest(
        action=td.cast_skill(),
        party=[_traveler(constellation=1)],
        character_inputs={CHARACTER_ID: TravelerDendroInputs(skill_hit=False)},
    )
    assert calculate_action(c1_miss_req).energy_events == []

    # C3 与 C5 技能等级加级
    c3_res = calculate_action(ActionRequest(action=td.cast_skill(level=10), party=[_traveler(constellation=3)]))
    c0_skill = calculate_action(ActionRequest(action=td.cast_skill(level=10), party=[_traveler(constellation=0)]))
    assert c3_res.damages[0].expected / c0_skill.damages[0].expected == pytest.approx(4.896 / 4.1472, rel=1e-4)

    c5_res = calculate_action(ActionRequest(action=td.cast_lamp_tick(level=10), party=[_traveler(constellation=5)]))
    c0_tick = calculate_action(ActionRequest(action=td.cast_lamp_tick(level=10), party=[_traveler(constellation=0)]))
    assert c5_res.damages[0].expected / c0_tick.damages[0].expected == pytest.approx(1.7034 / 1.44288, rel=1e-4)

    # A4 生效与不生效（突破 4 以上按实时精通给战技 +0.15%/EM、爆发 +0.10%/EM）
    em_only = 200.0
    a0_skill = calculate_action(ActionRequest(
        action=td.cast_skill(),
        party=[_traveler(ascension=3, em_sub=em_only)],
    ))
    a4_skill = calculate_action(ActionRequest(
        action=td.cast_skill(),
        party=[_traveler(ascension=4, em_sub=em_only)],
    ))
    # 75(剧情永久精通) + 200 = 275 EM -> +41.25% 战技增伤
    expected_bonus = 275.0 * 0.0015
    assert a4_skill.damages[0].expected / a0_skill.damages[0].expected == pytest.approx(1.0 + expected_bonus, rel=1e-4)

    a0_burst = calculate_action(ActionRequest(
        action=td.cast_lamp_tick(),
        party=[_traveler(ascension=3, em_sub=em_only)],
    ))
    a4_burst = calculate_action(ActionRequest(
        action=td.cast_lamp_tick(),
        party=[_traveler(ascension=4, em_sub=em_only)],
    ))
    assert a4_burst.damages[0].expected / a0_burst.damages[0].expected == pytest.approx(
        1.0 + 275.0 * 0.0010, rel=1e-4
    )

    # A1、C4、C6 生效与不生效
    party_c6 = [_traveler(ascension=6, constellation=6)]
    burst_req = apply_action_result(
        ActionRequest(
            action=td.cast_burst(),
            party=party_c6,
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='electro', lotuslight_stacks=3, on_field_in_lamp=True)
            },
        ),
        calculate_action(ActionRequest(
            action=td.cast_burst(),
            party=party_c6,
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='electro', lotuslight_stacks=3, on_field_in_lamp=True)
            },
        )),
    )
    # 3 + C4(5) = 8 层 -> +48 EM；C6 +12% 草伤与 +12% 雷伤
    assert burst_req.character_states[CHARACTER_ID].lotuslight_stacks == 8
    from gi_simulator.engine.member_stats import resolve_member_stats
    stats = resolve_member_stats(burst_req, 0)
    assert stats['elemental_mastery'] == pytest.approx(75.0 + 48.0)

    c0_burst_req = apply_action_result(
        ActionRequest(
            action=td.cast_burst(),
            party=[_traveler(ascension=6, constellation=0)],
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='electro', lotuslight_stacks=8, on_field_in_lamp=True)
            },
        ),
        calculate_action(ActionRequest(
            action=td.cast_burst(),
            party=[_traveler(ascension=6, constellation=0)],
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='electro', lotuslight_stacks=8, on_field_in_lamp=True)
            },
        )),
    )
    # 对比 C6 与 C0 同层数下：普通普攻草伤不会变，草元素爆发伤害多 +12% 草伤
    # C0 A4(123 * 0.1% = 12.3%), C6 A4(12.3%) + C6(12%) -> 1.243 / 1.123
    c6_tick = calculate_action(burst_req.model_copy(update={'action': td.cast_lamp_tick(level=10)})).damages[0].expected
    c0_tick_same_em = calculate_action(c0_burst_req.model_copy(update={'action': td.cast_lamp_tick(level=10)})).damages[0].expected
    # C5 使爆发+3级，这里先用同级 C5 vs C6 或直接按倍率比例校验
    assert c6_tick / c0_tick_same_em == pytest.approx((1.7034 / 1.44288) * (1.243 / 1.123), rel=1e-4)

    # 不在场（on_field_in_lamp=False）时不享受 A1/C6
    off_field_req = apply_action_result(
        ActionRequest(
            action=td.cast_burst(),
            party=party_c6,
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='electro', lotuslight_stacks=3, on_field_in_lamp=False)
            },
        ),
        calculate_action(ActionRequest(
            action=td.cast_burst(),
            party=party_c6,
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='electro', lotuslight_stacks=3, on_field_in_lamp=False)
            },
        )),
    )
    off_stats = resolve_member_stats(off_field_req, 0)
    assert off_stats['elemental_mastery'] == pytest.approx(75.0)
    off_tick = calculate_action(off_field_req.model_copy(update={'action': td.cast_lamp_tick(level=10)})).damages[0].expected
    # 不在场时 EM=75 (A4=7.5%)，无 C6 12% 草伤
    assert c6_tick / off_tick == pytest.approx(1.243 / 1.075, rel=1e-4)

    # A1 未解锁时 C4 不叠层
    a0_c4_req = apply_action_result(
        ActionRequest(
            action=td.cast_burst(),
            party=[_traveler(ascension=0, constellation=4)],
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='hydro', lotuslight_stacks=3)
            },
        ),
        calculate_action(ActionRequest(
            action=td.cast_burst(),
            party=[_traveler(ascension=0, constellation=4)],
            character_inputs={
                CHARACTER_ID: TravelerDendroInputs(transfig_element='hydro', lotuslight_stacks=3)
            },
        )),
    )
    assert a0_c4_req.character_states[CHARACTER_ID].lotuslight_stacks == 0


def test_battle_skill_particles_icd_and_c1():
    party_c0 = [_traveler(constellation=0)]
    party_c1 = [_traveler(constellation=1)]
    res_c0 = simulate_battle(BattleRequest(
        party=party_c0,
        seed=42,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    res_c1 = simulate_battle(BattleRequest(
        party=party_c1,
        seed=42,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert res_c0.completed and res_c1.completed
    particle_logs = [
        log for log in res_c1.logs
        if log.kind == 'energy' and log.actor == CHARACTER_ID and log.details.get('reason') == 'particle_pickup'
    ]
    assert len(particle_logs) == 1
    gained_particles = particle_logs[0].details['after'] - particle_logs[0].details['before']
    assert gained_particles in (pytest.approx(2 * 3.0 * 1.2), pytest.approx(3 * 3.0 * 1.2))
    c0_last_energy = [log for log in res_c0.logs if log.kind == 'energy' and log.actor == CHARACTER_ID][-1].details['after']
    c1_last_energy = [log for log in res_c1.logs if log.kind == 'energy' and log.actor == CHARACTER_ID][-1].details['after']
    assert c1_last_energy - c0_last_energy == pytest.approx(3.5)

    # 同种子可复现
    res2 = simulate_battle(BattleRequest(
        party=party_c1,
        seed=42,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    res2_last_energy = [log for log in res2.logs if log.kind == 'energy' and log.actor == CHARACTER_ID][-1].details['after']
    assert res2_last_energy == c1_last_energy


def test_battle_burst_timings_c2_and_snapshot_vs_live_a4():
    # C0 草灯莲持续 12s (54..774 帧)，第 91 帧起每 90 帧一次，共 8 次：91, 181, 271, 361, 451, 541, 631, 721
    res_c0 = simulate_battle(BattleRequest(
        party=[_traveler(constellation=0)],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=1000)])],
    ))
    assert res_c0.completed, res_c0.error
    tick_name = td.lamp_tick().name
    explode_name = td.lamp_explode().name
    c0_ticks = [
        log for log in res_c0.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == tick_name
    ]
    assert [log.frame for log in c0_ticks] == [91, 181, 271, 361, 451, 541, 631, 721]

    # C2 草灯莲延长 3s 至 15s (54..954 帧)，共 10 次：91..901
    res_c2 = simulate_battle(BattleRequest(
        party=[_traveler(constellation=2)],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=1000)])],
    ))
    c2_ticks = [
        log for log in res_c2.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == tick_name
    ]
    assert [log.frame for log in c2_ticks] == [91, 181, 271, 361, 451, 541, 631, 721, 811, 901]

    # 第 54 帧锁面板：第 91 帧与第 721 帧之间 A1 精通从 6 涨到 60，A4(live) 会让后续伤害递增；
    assert c0_ticks[-1].details['amount'] > c0_ticks[0].details['amount']

    # 锁面板验证：第 54 帧之后才施放宗室四件套（+20% 攻击力），草灯莲攻击不吃该攻击力加成
    noblesse = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
        substats={},
        sets={'noblesseoblige': 4},
    )
    res_noblesse = simulate_battle(BattleRequest(
        party=[_traveler(constellation=0), PartyMember(character=load_character('xingqiu'), artifacts=noblesse)],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=60),
            Swap(actor='xingqiu'),
            ActionCommand(action='burst'),
            Wait(frames=800),
        ])],
    ))
    noblesse_first_tick = next(
        log for log in res_noblesse.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == tick_name
    )
    assert noblesse_first_tick.details['amount'] == pytest.approx(c0_ticks[0].details['amount'], rel=1e-6)


def test_battle_transfigurations_hydro_electro_pyro_and_single_transfig():
    # 水幻变：行秋 E 第 29 帧（或先 Q 后草主 Q）触发，检查从幻变帧 +15 起每 90 帧一次，且仅幻变一次
    hydro_party = [_traveler(constellation=0), PartyMember(character=load_character('xingqiu'))]
    res_hydro = simulate_battle(BattleRequest(
        party=hydro_party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=60),
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            Wait(frames=800),
        ])],
    ))
    tick_name = td.lamp_tick().name
    explode_name = td.lamp_explode().name
    transfig_logs = [log for log in res_hydro.logs if log.kind == 'travelerdendro_lamp_transfig']
    assert len(transfig_logs) == 1
    assert transfig_logs[0].details['element'] == 'hydro'
    t_hydro = transfig_logs[0].frame
    hydro_ticks = [
        log.frame for log in res_hydro.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == tick_name
    ]
    assert hydro_ticks[0] == 91  # 幻变前已有第 91 帧
    assert hydro_ticks[1:] == list(range(t_hydro + 15, 775, 90))

    # 雷幻变：菲谢尔 E 触发，幻变后 +15 帧起每 54 帧一次
    electro_party = [_traveler(constellation=0), PartyMember(character=load_character('fischl'))]
    res_electro = simulate_battle(BattleRequest(
        party=electro_party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=60),
            Swap(actor='fischl'),
            ActionCommand(action='skill'),
            Wait(frames=800),
        ])],
    ))
    t_electro = [log for log in res_electro.logs if log.kind == 'travelerdendro_lamp_transfig'][0].frame
    electro_ticks = [
        log.frame for log in res_electro.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == tick_name
    ]
    assert electro_ticks[1:] == list(range(t_electro + 15, 775, 54))

    # 火幻变：班尼特 E 触发，60 帧后激烈爆发（2U 无 ICD）并结束草灯莲
    pyro_party = [_traveler(constellation=0), PartyMember(character=load_character('bennett'))]
    res_pyro = simulate_battle(BattleRequest(
        party=pyro_party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=60),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            Wait(frames=800),
        ])],
    ))
    t_pyro = [log for log in res_pyro.logs if log.kind == 'travelerdendro_lamp_transfig'][0].frame
    explode_logs = [
        log for log in res_pyro.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == explode_name
    ]
    assert len(explode_logs) == 1
    assert explode_logs[0].frame == t_pyro + 60
    # 火幻变后不再有普通草灯莲攻击
    pyro_ticks = [
        log for log in res_pyro.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('skill') == tick_name
    ]
    assert all(log.frame <= t_pyro for log in pyro_ticks)


def test_battle_swirl_triggers_transfiguration():
    # 先用班尼特挂火，草主放 Q，再切万叶放 E 触发火扩散，5 帧后使草灯莲发生火幻变
    party = [
        _traveler(constellation=0),
        PartyMember(character=load_character('bennett')),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]
    res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            Swap(actor='travelerdendro'),
            ActionCommand(action='burst'),
            Wait(frames=60),
            Swap(actor='kaedeharakazuha'),
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert res.completed, res.error
    swirl_logs = [log for log in res.logs if log.kind == 'reaction' and log.details.get('reaction') == Reaction.SWIRL.value]
    assert len(swirl_logs) >= 1
    transfig_logs = [log for log in res.logs if log.kind == 'travelerdendro_lamp_transfig']
    assert len(transfig_logs) == 1
    assert transfig_logs[0].details['element'] == 'pyro'
    assert transfig_logs[0].frame == swirl_logs[0].frame + 5


def test_battle_a1_c6_swap_removal_and_single_lamp_replacement():
    party = [_traveler(ascension=6, constellation=6), PartyMember(character=load_character('xingqiu'))]
    res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=80),
            Swap(actor='xingqiu'),
            Wait(frames=60),
        ])],
    ))
    assert res.completed, res.error
    expire_a1 = [log for log in res.logs if log.kind == 'state_expire' and log.details.get('key') == 'travelerdendro.a1']
    expire_c6 = [log for log in res.logs if log.kind == 'state_expire' and log.details.get('key') == 'travelerdendro.c6']
    assert len(expire_a1) >= 1
    assert len(expire_c6) >= 1

    # 再次施放爆发会替换旧草灯莲（同时只存在一个）
    res_replace = simulate_battle(BattleRequest(
        party=[_traveler(constellation=0)],
        damage_mode='expected',
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=1250),
            ActionCommand(action='burst'),
            Wait(frames=900),
        ])],
    ))
    spawns = [log for log in res_replace.logs if log.kind == 'travelerdendro_lamp_spawn']
    assert len(spawns) == 2


def test_battle_non_transfig_elements_and_physical():
    # 验证物理攻击与冰元素攻击（非水/雷/火）不触发莲光幻变
    party = [_traveler(constellation=0), PartyMember(character=load_character('kaeya'))]
    res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=60),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            Swap(actor='kaeya'),
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert res.completed, res.error
    assert [log for log in res.logs if log.kind == 'travelerdendro_lamp_transfig'] == []

