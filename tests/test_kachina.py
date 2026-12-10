"""卡齐娜机制与按帧战斗验收测试。"""
from pathlib import Path
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    NightsoulBurstEvent,
    PartyMember,
    Reaction,
    ReactionContext,
    ReactionEvent,
    Rotation,
    ShieldEndEvent,
    ShieldEvent,
    Swap,
    Wait,
    apply_action_result,
    apply_effects,
    artifacts_from_stats,
    calculate_action,
    load_battle_config,
    load_character,
    run_battle_config,
    simulate_battle,
)
from gi_simulator.catalog.characters import KACHINA
from gi_simulator.engine.events import dispatch_events
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import NightsoulConsumeEvent
from gi_simulator.skills.kachina import actions as kachina
from gi_simulator.skills.kachina.definition import DEFINITION
from gi_simulator.skills.kachina.models import KachinaState

KID = KACHINA.character_id


def _party(*, constellation=0, ascension=6, allies=()):
    arts = artifacts_from_stats(
        main_stats={'sands': 'defense_percent', 'goblet': 'geo_damage_bonus', 'circlet': 'crit_damage'},
        substats={'defense_percent': 30, 'crit_rate': 30, 'crit_damage': 60},
    )
    kachina_char = load_character('kachina').model_copy(update={'ascension': ascension})
    members = [PartyMember(character=kachina_char, artifacts=arts, constellation=constellation)]
    for key in allies:
        members.append(PartyMember(character=load_character(key)))
    return members


def test_registration_and_upstream_data():
    registration = character_registration('kachina')
    assert registration.key == 'kachina'
    assert registration.character_id == KID
    assert registration.energy_max == 70
    assert registration.constellation_id == 10001
    resolve(registration.validate_data)(None)


def test_multipliers_and_talent_upgrades():
    # 1 级与 10 级倍率抽查，以及 C3/C5 加级（Skill.multiplier 为小数比例）
    assert kachina.normal_attack_1(level=1).multiplier == pytest.approx(0.493984, rel=1e-4)
    assert kachina.normal_attack_1(level=10).multiplier == pytest.approx(0.97648, rel=1e-4)
    assert kachina.twirly_ride(level=1).multiplier == pytest.approx(0.8776, rel=1e-4)
    assert kachina.twirly_ride(level=10).multiplier == pytest.approx(1.57968, rel=1e-4)
    assert kachina.twirly_independent(level=10).multiplier == pytest.approx(1.14768, rel=1e-4)
    assert kachina.twirly_independent(level=13).multiplier == pytest.approx(1.3549, rel=1e-4)
    assert kachina.burst(level=10).multiplier == pytest.approx(6.9264, rel=1e-4)
    assert kachina.burst(level=13).multiplier == pytest.approx(8.177, rel=1e-4)

    req_c3 = ActionRequest(action=kachina.cast_skill(level=10), party=_party(constellation=3))
    assert DEFINITION.action_level(req_c3, 'combat2') == 13
    req_c5 = ActionRequest(action=kachina.cast_burst(level=10), party=_party(constellation=5))
    assert DEFINITION.action_level(req_c5, 'combat3') == 13


def test_skill_ride_dismount_and_nightsoul_depletion():
    party = _party(ascension=0)
    # 点按召唤独立冲天转转：60 点夜魂值，不搭乘
    req = ActionRequest(action=kachina.cast_skill(), party=party, character_states={KID: KachinaState()})
    res = calculate_action(req)
    req = apply_action_result(req, res)
    state = req.character_states[KID]
    assert state.blessing is True
    assert state.twirly_active is True
    assert state.mounted is False
    assert state.nightsoul == pytest.approx(60.0)

    # 切换搭乘 -> 脱离
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': kachina.cast_skill_ride()})))
    assert req.character_states[KID].mounted is True
    # 搭乘时不能直接用普通攻击键
    with pytest.raises(ValueError):
        calculate_action(req.model_copy(update={'action': DEFINITION.action('normal_attack_1', 10, 'base')}))

    assert kachina.twirly_ride().nightsoul is True
    assert kachina.twirly_independent().nightsoul is True
    assert kachina.burst().nightsoul is False

    # 连续 6 次搭乘冲击消耗 60 点夜魂值并结束加持
    for i in range(6):
        slam_res = calculate_action(req.model_copy(update={'action': kachina.cast_ride_slam()}))
        req = apply_action_result(req, slam_res)
        if i < 5:
            assert req.character_states[KID].blessing is True
            assert req.character_states[KID].nightsoul == pytest.approx(60.0 - 10.0 * (i + 1))
        else:
            assert req.character_states[KID].blessing is False
            assert req.character_states[KID].twirly_active is False
            assert req.character_states[KID].nightsoul == pytest.approx(0.0)


def test_a1_and_a4_passives():
    # A1：未突破不触发，突破 1 在夜魂迸发后 +20% 岩伤
    req_a0 = ActionRequest(action=kachina.cast_skill(), party=_party(ascension=0), character_states={KID: KachinaState()})
    res_a0 = ActionEffects()
    dispatch_events(req_a0, [NightsoulBurstEvent(source_id=KID)], res_a0)
    assert req_a0.character_states[KID].a1_active is False

    req_a1 = ActionRequest(action=kachina.cast_skill(), party=_party(ascension=1), character_states={KID: KachinaState()})
    res_a1 = ActionEffects()
    dispatch_events(req_a1, [NightsoulBurstEvent(source_id=KID)], res_a1)
    assert req_a1.character_states[KID].a1_active is True
    dmg_a0 = calculate_action(req_a0.model_copy(update={'action': kachina.cast_burst()})).damages[0]
    dmg_a1 = calculate_action(req_a1.model_copy(update={'action': kachina.cast_burst()})).damages[0]
    assert dmg_a1.expected > dmg_a0.expected
    assert any(u.name == '山的回声' for u in dmg_a1.buff_usages)

    # A4：冲天转转伤害提升 20% 防御力（加算基础伤害）；爆发不受 A4 加成
    req_no_a4 = ActionRequest(action=kachina.cast_skill_hold(), party=_party(ascension=1), character_states={KID: KachinaState()})
    req_no_a4 = apply_action_result(req_no_a4, calculate_action(req_no_a4))
    dmg_no_a4 = calculate_action(req_no_a4.model_copy(update={'action': kachina.cast_ride_slam()})).damages[0].expected

    req_with_a4 = ActionRequest(action=kachina.cast_skill_hold(), party=_party(ascension=6), character_states={KID: KachinaState()})
    req_with_a4 = apply_action_result(req_with_a4, calculate_action(req_with_a4))
    slam_a4 = calculate_action(req_with_a4.model_copy(update={'action': kachina.cast_ride_slam()}))
    assert slam_a4.damages[0].expected > dmg_no_a4
    assert any(u.name == '坚岩之重' for u in slam_a4.damages[0].buff_usages)

    burst_a4 = calculate_action(req_with_a4.model_copy(update={'action': kachina.cast_burst()}))
    assert all(u.name != '坚岩之重' for u in burst_a4.damages[0].buff_usages)


def test_c1_c2_c4_c6_explicit():
    # C1：结晶盾与月结晶回能 3 点，5s 冷却
    req_c0 = ActionRequest(action=kachina.cast_skill(), party=_party(constellation=0), character_states={KID: KachinaState()})
    res_c0 = ActionEffects()
    dispatch_events(req_c0, [ShieldEvent(source_id=KID, shield_type='crystallize', element='hydro', absorption=1000)], res_c0)
    assert not res_c0.energy_events

    req_c1 = ActionRequest(action=kachina.cast_skill(), party=_party(constellation=1), character_states={KID: KachinaState()})
    res_c1 = ActionEffects()
    dispatch_events(req_c1, [ShieldEvent(source_id=KID, shield_type='crystallize', element='hydro', absorption=1000)], res_c1)
    assert len(res_c1.energy_events) == 1
    assert res_c1.energy_events[0].amount == 3
    assert req_c1.character_states[KID].c1_energy_ready is False
    # 冷却中不重复触发
    res_c1_cd = ActionEffects()
    dispatch_events(req_c1, [ReactionEvent(source_id=KID, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=(Element.HYDRO, Element.GEO))], res_c1_cd)
    assert not res_c1_cd.energy_events

    # 冷却就绪时，月结晶触发同样恢复 3 点能量
    req_c1_lunar = ActionRequest(action=kachina.cast_skill(), party=_party(constellation=1), character_states={KID: KachinaState()})
    res_c1_lunar = ActionEffects()
    dispatch_events(req_c1_lunar, [ReactionEvent(source_id=KID, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=(Element.HYDRO, Element.GEO))], res_c1_lunar)
    assert len(res_c1_lunar.energy_events) == 1
    assert res_c1_lunar.energy_events[0].amount == 3

    # C2：爆发时若无冲天转转则召唤并获得 20 夜魂值；若有则恢复 20 夜魂值
    req_c2 = ActionRequest(action=kachina.cast_burst(), party=_party(constellation=2), character_states={KID: KachinaState()})
    req_c2 = apply_action_result(req_c2, calculate_action(req_c2))
    assert req_c2.character_states[KID].twirly_active is True
    assert req_c2.character_states[KID].nightsoul == pytest.approx(20.0)
    # 再次施放爆发恢复 20 点至 40 点
    req_c2 = apply_action_result(req_c2, calculate_action(req_c2))
    assert req_c2.character_states[KID].nightsoul == pytest.approx(40.0)

    # C4：领域期间仅当前场上角色防御力 +8%
    req_c4 = ActionRequest(
        action=kachina.cast_burst(),
        party=_party(constellation=4, allies=('furina',)),
        active_index=0,
        character_states={KID: KachinaState()},
    )
    req_c4 = apply_action_result(req_c4, calculate_action(req_c4))
    assert req_c4.character_states[KID].field_active is True
    kachina_def_on = resolve_member_stats(req_c4, 0)['defense']
    furina_def_off = resolve_member_stats(req_c4, 1)['defense']
    req_c4_off = req_c4.model_copy(update={'active_index': 1})
    kachina_def_off = resolve_member_stats(req_c4_off, 0)['defense']
    furina_def_on = resolve_member_stats(req_c4_off, 1)['defense']
    assert kachina_def_on > kachina_def_off
    assert furina_def_on > furina_def_off

    # C6：护盾被摧毁或替换触发 200% 防御力岩伤，5s 冷却
    req_c6 = ActionRequest(action=kachina.cast_skill(), party=_party(constellation=6), character_states={KID: KachinaState()})
    res_c6 = ActionEffects()
    dispatch_events(req_c6, [ShieldEndEvent(source_id=KID, key='character:10000100', target_id=KID, reason='broken')], res_c6)
    assert len(res_c6.followups) == 1
    assert res_c6.followups[0].skill.source.key == 'c6_blast'
    assert req_c6.character_states[KID].c6_ready is False
    # 冷却中不触发
    res_c6_cd = ActionEffects()
    dispatch_events(req_c6, [ShieldEndEvent(source_id=KID, key='character:10000100', target_id=KID, reason='broken')], res_c6_cd)
    assert not res_c6_cd.followups


def test_battle_twirly_lifecycle_particles_a1_c4_and_recast():
    party = _party(constellation=4, ascension=6, allies=('furina',))
    # 点按 E -> 等待 13 秒（6 次独立冲击耗尽 60 夜魂）-> 校验周期、产球、夜魂迸发 A1 与到期
    result = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        seed=0,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Wait(frames=800),
        ])],
    ))
    assert result.completed is True
    assert result.error is None
    assert '出击，冲天转转！ · 冲天转转独立伤害' in result.damage_by_skill
    assert '现在，认真时间！ · 技能伤害' in result.damage_by_skill

    # 引擎自动产生夜魂迸发事件并触发 A1「山的回声」（岩伤 +20%）
    assert any(e.kind == 'nightsoul_burst' for e in result.logs)
    a1_hits = [
        e for e in result.logs
        if e.kind == 'damage' and any(u.get('name') == '山的回声' for u in e.details.get('buff_usages', []))
    ]
    assert len(a1_hits) >= 1

    # 爆发结束后（12s = 720 帧）field_active 与 a1_active 应已到期
    final_state = result.final_state['characters'][str(KID)]
    assert final_state['field_active'] is False
    assert final_state['a1_active'] is False
    assert final_state['twirly_active'] is False
    assert final_state['blessing'] is False

    # 产球日志应存在岩微粒
    particles = [e for e in result.logs if e.kind == 'particles_spawn' and e.details.get('element') == 'geo']
    assert len(particles) >= 1

    # 长按 E 搭乘 -> 普攻转为 ride_slam -> 再按 E 脱离（不进冷却！）-> 切人退场
    recast_res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold'),
            ActionCommand(action='normal'),
            ActionCommand(action='skill'),  # 脱离
            ActionCommand(action='skill'),  # 再次搭乘（不应触发冷却报错）
            Swap(actor='furina'),          # 搭乘中退场自动转为独立冲天转转
            Wait(frames=300),
        ])],
    ))
    assert recast_res.completed is True
    assert recast_res.error is None
    assert '出击，冲天转转！ · 冲天转转搭乘伤害' in recast_res.damage_by_skill
    assert '出击，冲天转转！ · 冲天转转独立伤害' in recast_res.damage_by_skill


def test_battle_c1_shard_pickup_and_c6_shield_break_and_replace():
    party = _party(constellation=6, ascension=6, allies=('furina', 'zhongli'))
    # 1. 结晶晶片拾取（C1 搭乘/脱离拾取 + 回能及 5s 冷却）与结晶盾被替换触发 C6（含 5s 冷却）
    res_replace = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Wait(frames=60),
            Swap(actor='kachina'),
            ActionCommand(action='burst'),       # 消耗 70 能量并召唤独立转转（C2），随后触发水结晶
            Wait(frames=180),                    # 至少一次独立转转命中产生晶片并可拾取
            ActionCommand(action='skill'),       # C1 搭乘时自动拾取晶片（获得结晶盾 + 回 3 能量）
            Wait(frames=150),
            ActionCommand(action='normal'),      # 再次水结晶产生新晶片
            Wait(frames=60),
            ActionCommand(action='skill'),       # C1 脱离时拾取新晶片，替换旧结晶盾 -> 触发 C6！（仍在 C1 5s 冷却内不重复回能）
            Wait(frames=10),
        ])],
    ))
    assert res_replace.completed is True
    assert res_replace.error is None
    assert '这一次，我一定要赢' in res_replace.damage_by_skill
    c1_energy_logs = [e for e in res_replace.logs if e.kind == 'energy' and e.details.get('reason') == 'kachina.c1']
    assert len(c1_energy_logs) == 1
    assert c1_energy_logs[0].details['after'] - c1_energy_logs[0].details['before'] == pytest.approx(3.0)

    # 2. 护盾被敌人攻击摧毁触发 C6，5 秒冷却内再次摧毁不触发，5 秒后可再次触发
    res_break = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Swap(actor='zhongli'),
            ActionCommand(action='skill_hold'),
            Swap(actor='kachina'),
            ActionCommand(action='skill'),                               # 召唤独立转转产结晶晶片
            Wait(frames=120),
            ActionCommand(action='normal', incoming_damage=200000.0),  # 第 1 次破盾（玉璋护盾）触发 C6
            ActionCommand(action='skill'),                               # C1 搭乘拾取结晶盾
            ActionCommand(action='normal', incoming_damage=200000.0),  # 5s 冷却内破盾（结晶盾）不触发 C6
            Wait(frames=600),                                          # 等待超过 5s 且钟离 E 冷却就绪
            Swap(actor='zhongli'),
            ActionCommand(action='skill_hold'),
            Swap(actor='kachina'),
            ActionCommand(action='normal', incoming_damage=200000.0),  # 冷却结束后第 2 次破盾触发 C6
            Wait(frames=10),
        ])],
    ))
    assert res_break.completed is True
    assert res_break.error is None
    c6_hits = [e for e in res_break.logs if e.kind == 'damage' and e.details.get('skill') == '这一次，我一定要赢']
    assert len(c6_hits) == 2

    # 3. 按帧战斗中月结晶触发 C1 回能（含 5 秒冷却）
    res_lunar = simulate_battle(BattleRequest(
        party=_party(constellation=1, ascension=6, allies=('furina',)),
        damage_mode='expected',
        log_mode='full',
        reaction_context=ReactionContext(enabled_variants={Reaction.LUNAR_CRYSTALLIZE}),
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Wait(frames=60),
            Swap(actor='kachina'),
            ActionCommand(action='burst'),       # 消耗 70 能量
            ActionCommand(action='skill'),
            Wait(frames=400),
        ])],
    ))
    assert res_lunar.completed is True
    assert res_lunar.error is None
    lunar_c1_logs = [e for e in res_lunar.logs if e.kind == 'energy' and e.details.get('reason') == 'kachina.c1']
    assert len(lunar_c1_logs) >= 1
    assert lunar_c1_logs[0].details['after'] - lunar_c1_logs[0].details['before'] == pytest.approx(3.0)


def test_battle_config_runs():
    cfg_path = Path(__file__).resolve().parents[1] / 'configs' / 'battle' / 'kachina.run.json'
    req = load_battle_config(cfg_path)
    req = req.model_copy(update={'output': None, 'text': None})
    result = run_battle_config(cfg_path) if False else simulate_battle(req)
    assert result.completed is True
    assert result.error is None
    assert result.total_damage > 0
