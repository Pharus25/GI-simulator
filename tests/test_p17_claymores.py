"""P17 三星武器 B（旅行剑、以理服人、铁影阔剑、飞天大御剑）单元测试与按帧战斗验证。"""
import copy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Enemy,
    HealthState,
    PartyMember,
    Rotation,
    Skill,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties, weapon_stats
from gi_simulator.equipment.weapons.debate_club.definition import (
    MECHANISMS as DEBATE_MECHANISMS,
    PASSIVE_NAME as DEBATE_PASSIVE_NAME,
    passive_summary as debate_summary,
)
from gi_simulator.equipment.weapons.debate_club.mechanics import expire_debate_club
from gi_simulator.equipment.weapons.debate_club.validation import validate_passive as validate_debate
from gi_simulator.equipment.weapons.ferrous_shadow.definition import (
    MECHANISMS as FERROUS_MECHANISMS,
    passive_summary as ferrous_summary,
)
from gi_simulator.equipment.weapons.ferrous_shadow.validation import validate_passive as validate_ferrous
from gi_simulator.equipment.weapons.skyrider_greatsword.definition import (
    MECHANISMS as SKYRIDER_MECHANISMS,
    passive_summary as skyrider_summary,
)
from gi_simulator.equipment.weapons.skyrider_greatsword.mechanics import expire_skyrider_greatsword
from gi_simulator.equipment.weapons.skyrider_greatsword.validation import validate_passive as validate_skyrider
from gi_simulator.equipment.weapons.travelers_handy_sword.definition import (
    MECHANISMS as TRAVELER_MECHANISMS,
    passive_summary as traveler_summary,
)
from gi_simulator.equipment.weapons.travelers_handy_sword.validation import validate_passive as validate_traveler
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.noelle import actions as noelle_actions
from gi_simulator.skills.razor import actions as razor_actions


def _member(char_key, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement),
    )


def _health_state(member, ratio=0.5):
    hp = resolve_member_stats(ActionRequest(
        party=[member],
        action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)['hp']
    return {member.character.id: HealthState(current=hp * ratio, maximum=hp)}


def _action_request(party, *, action, caster_index=0, active_index=0, hit=True, health_states=None):
    return ActionRequest(
        party=party,
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        hit=hit,
        enemy=Enemy(level=90),
        health_states=health_states or {},
    )


def _damage_math(base_dmg, dmg_bonus_pct, *, enemy_level=90, char_level=90, res=0.10):
    def_mult = (char_level + 100) / ((char_level + 100) + (enemy_level + 100))
    return base_dmg * (1 + dmg_bonus_pct / 100) * def_mult * (1 - res)


def _base_attack(member):
    return (
        fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
        + weapon_stats(member.character, member.weapon)['base_attack']
    )


# --- 1. 参数、描述校验与机制注册 ---


def test_r1_to_r5_parameters_validation_and_mechanisms():
    traveler = [resolve_weapon_properties(WeaponBuild(key='travelershandysword', refinement=r))[3] for r in range(1, 6)]
    assert traveler == [[1.0], [1.25], [1.5], [1.75], [2.0]]
    assert traveler_summary(traveler[0]) == {'healing_from_max_hp': 1.0}

    debate = [resolve_weapon_properties(WeaponBuild(key='debateclub', refinement=r))[3] for r in range(1, 6)]
    assert debate == [[60.0], [75.0], [90.0], [105.0], [120.0]]
    assert debate_summary(debate[0]) == {'damage_from_attack': 60.0}

    ferrous = [resolve_weapon_properties(WeaponBuild(key='ferrousshadow', refinement=r))[3] for r in range(1, 6)]
    assert ferrous == [[70.0, 30.0], [75.0, 35.0], [80.0, 40.0], [85.0, 45.0], [90.0, 50.0]]
    assert ferrous_summary(ferrous[0]) == {'hp_threshold': 70.0, 'charged_damage_bonus': 30.0}

    skyrider = [resolve_weapon_properties(WeaponBuild(key='skyridergreatsword', refinement=r))[3] for r in range(1, 6)]
    assert skyrider == [[6.0], [7.0], [8.0], [9.0], [10.0]]
    assert skyrider_summary(skyrider[0]) == {'attack_percent_per_stack': 6.0}

    for key, fn in (
        ('travelershandysword', validate_traveler),
        ('debateclub', validate_debate),
        ('ferrousshadow', validate_ferrous),
        ('skyridergreatsword', validate_skyrider),
    ):
        record = read_weapon_data(key)[0]['r1']
        with pytest.raises(ValueError):
            fn({**record, 'description': '被篡改的描述'}, 1)
        with pytest.raises(ValueError):
            fn({**record, 'values': []}, 1)

    for key, mechs in (
        ('travelershandysword', TRAVELER_MECHANISMS),
        ('debateclub', DEBATE_MECHANISMS),
        ('ferrousshadow', FERROUS_MECHANISMS),
        ('skyridergreatsword', SKYRIDER_MECHANISMS),
    ):
        assert equipment_registration(f'weapon:{key}').mechanisms_loader is not None
        for m in mechs:
            assert m['id'].startswith(f'weapon:{key}.')
            assert resolve(m['implementation'])


# --- 2. 旅行剑 travelershandysword ---


@pytest.mark.parametrize(('refinement', 'pct'), [(1, 0.01), (5, 0.02)])
def test_travelers_handy_sword_heals_on_field_particles_r1_and_r5(refinement, pct):
    kaeya = _member('kaeya', 'travelershandysword', refinement=refinement)
    out = simulate_battle(BattleRequest(
        party=[kaeya],
        enemy=Enemy(level=90),
        health_states=_health_state(kaeya, 0.5),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert out.completed, out.error
    stats = resolve_member_stats(ActionRequest(
        party=[kaeya],
        action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    expected_heal = stats['hp'] * pct
    pickups = [e for e in out.logs if e.kind == 'particles_pickup']
    assert len(pickups) == 1
    heals = [e for e in out.logs if e.kind == 'healing' and e.frame == pickups[0].frame]
    assert len(heals) == 1
    assert heals[0].details['target'] == kaeya.character.id
    assert heals[0].details['amount'] == pytest.approx(expected_heal)


def test_travelers_handy_sword_off_field_does_not_heal_and_isolates_holders():
    bennett = _member('bennett', 'travelershandysword', refinement=5)
    kaeya = _member('kaeya', 'travelershandysword', refinement=5)
    out = simulate_battle(BattleRequest(
        party=[bennett, kaeya],
        enemy=Enemy(level=90),
        health_states={**_health_state(bennett, 0.5), **_health_state(kaeya, 0.5)},
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert out.completed, out.error
    pickups = [e for e in out.logs if e.kind == 'particles_pickup']
    assert len(pickups) == 1
    heals = [e for e in out.logs if e.kind == 'healing' and e.frame == pickups[0].frame]
    assert len(heals) == 1
    assert heals[0].details['target'] == bennett.character.id


# --- 3. 以理服人 debateclub ---


def test_debate_club_explicit_guards_and_expiry():
    razor = _member('razor', 'debateclub', refinement=1)
    bennett = _member('bennett', 'favoniussword', refinement=1)
    party = [razor, bennett]

    # 后台施放战技不激活
    off_skill = _action_request(party, action=razor_actions.cast_skill(), caster_index=0, active_index=1)
    assert [e for e in calculate_action(off_skill).state_events if e.key.startswith('debateclub.')] == []

    # 前台施放战技激活 15s 效果并清冷却
    on_skill = _action_request(party, action=razor_actions.cast_skill(), caster_index=0, active_index=0)
    snapshot = copy.deepcopy(on_skill)
    res_skill = calculate_action(on_skill)
    assert on_skill == snapshot
    assert [(e.key, e.operation, e.duration) for e in res_skill.state_events if e.key.startswith('debateclub.')] == [
        ('debateclub.effect', 'refresh', 15),
        ('debateclub.icd', 'clear', None),
    ]

    # 战技自身命中不触发 proc；随后普攻命中触发 proc
    req_after_skill = apply_action_result(on_skill, res_skill)
    req_na = req_after_skill.model_copy(update={'action': razor_actions.normal_attack_1()})
    res_na = calculate_action(req_na)
    assert [(e.key, e.operation, e.duration) for e in res_na.state_events] == [
        ('debateclub.icd', 'activate', 3),
        ('debateclub.proc', 'activate', None),
    ]

    # 冷却中再次普攻不触发
    req_cd = apply_action_result(req_na, res_na)
    assert calculate_action(req_cd).state_events == []

    # 显式清除冷却后可再次触发；未命中或后台不触发；效果到期后不触发
    req_ready = expire_debate_club(req_cd, razor.character.id, 'icd')
    assert calculate_action(req_ready.model_copy(update={'hit': False})).state_events == []
    assert calculate_action(req_ready.model_copy(update={'active_index': 1})).state_events == []
    assert len(calculate_action(req_ready).state_events) == 2

    req_expired = expire_debate_club(req_ready, razor.character.id, 'effect')
    assert calculate_action(req_expired).state_events == []


@pytest.mark.parametrize(('refinement', 'mult'), [(1, 0.60), (5, 1.20)])
def test_debate_club_battle_damage_r1_and_r5(refinement, mult):
    razor = _member('razor', 'debateclub', refinement=refinement)
    out = simulate_battle(BattleRequest(
        party=[razor],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    stats = resolve_member_stats(ActionRequest(
        party=[razor],
        action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    expected_proc = _damage_math(stats['attack'] * mult, stats['physical_damage_bonus'] * 100)
    procs = [e for e in out.logs if e.kind == 'damage' and DEBATE_PASSIVE_NAME in e.details.get('skill', '')]
    normals = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1']
    assert len(normals) == 1
    assert len(procs) == 1
    assert procs[0].frame == normals[0].frame + 1
    assert not procs[0].details['critical']
    assert procs[0].details['amount'] == pytest.approx(expected_proc)


def test_debate_club_battle_icd_boundary_skill_reset_and_15s_expiry():
    razor = _member('razor', 'debateclub', refinement=5)
    # 雷泽 skill 持续 34 帧（冷却到第 325 帧就绪），normal_attack_1 命中帧为第 25 帧。
    out = simulate_battle(BattleRequest(
        party=[razor],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=135),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=1),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=4),
            ActionCommand(action='skill'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    normals = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1']
    procs = [e for e in out.logs if e.kind == 'damage' and DEBATE_PASSIVE_NAME in e.details.get('skill', '')]
    assert [n.frame for n in normals] == [95, 275, 321, 440]
    assert [p.frame for p in procs] == [96, 322, 441]

    # 15s (900 帧) 到期边界：skill 在第 0 帧开启（duration 74），第 900 帧命中仍触发，第 901 帧命中不触发
    out_900 = simulate_battle(BattleRequest(
        party=[razor],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=801),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    ))
    assert out_900.completed, out_900.error
    procs_900 = [e for e in out_900.logs if e.kind == 'damage' and DEBATE_PASSIVE_NAME in e.details.get('skill', '')]
    assert [p.frame for p in procs_900] == [901]

    out_901 = simulate_battle(BattleRequest(
        party=[razor],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=802),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    ))
    assert out_901.completed, out_901.error
    procs_901 = [e for e in out_901.logs if e.kind == 'damage' and DEBATE_PASSIVE_NAME in e.details.get('skill', '')]
    assert procs_901 == []


# --- 4. 铁影阔剑 ferrousshadow ---


@pytest.mark.parametrize(('refinement', 'threshold', 'bonus'), [(1, 0.70, 30.0), (5, 0.90, 50.0)])
def test_ferrous_shadow_hp_threshold_boundary_and_charged_only(refinement, threshold, bonus):
    noelle = _member('noelle', 'ferrousshadow', refinement=refinement)
    zhongli = _member('zhongli', 'favoniuslance', refinement=1)
    nid = noelle.character.id
    stats = resolve_member_stats(ActionRequest(
        party=[noelle],
        action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    ca_mult = noelle_actions.charged_attack().multiplier

    # 低于阈值（吃重击增伤）
    below = HealthState(current=1000 * (threshold - 0.01), maximum=1000.0)
    req_below = _action_request([noelle], action=noelle_actions.charged_attack(), health_states={nid: below})
    assert calculate_action(req_below).damages[0].non_critical == pytest.approx(
        _damage_math(stats['attack'] * ca_mult, bonus)
    )

    # 恰好等于阈值（按本地「低于」< 判断，不吃增伤）
    equal = HealthState(current=1000 * threshold, maximum=1000.0)
    req_equal = _action_request([noelle], action=noelle_actions.charged_attack(), health_states={nid: equal})
    assert calculate_action(req_equal).damages[0].non_critical == pytest.approx(
        _damage_math(stats['attack'] * ca_mult, 0.0)
    )

    # 后台重击也吃增伤（不限在场）
    req_off = _action_request(
        [noelle, zhongli], action=noelle_actions.charged_attack(),
        caster_index=0, active_index=1, health_states={nid: below},
    )
    assert calculate_action(req_off).damages[0].non_critical == pytest.approx(
        _damage_math(stats['attack'] * ca_mult, bonus)
    )

    # 普攻即使低于阈值也不吃增伤
    na = noelle_actions.normal_attack_1()
    req_na = _action_request([noelle], action=na, health_states={nid: below})
    assert calculate_action(req_na).damages[0].non_critical == pytest.approx(
        _damage_math(stats['attack'] * na.multiplier, 0.0)
    )


# --- 5. 飞天大御剑 skyridergreatsword ---


def test_skyrider_greatsword_explicit_stacks_cap_guards_and_isolation():
    razor = _member('razor', 'skyridergreatsword', refinement=5)
    beidou = _member('beidou', 'skyridergreatsword', refinement=1)
    party = [razor, beidou]

    req = _action_request(party, action=razor_actions.normal_attack_1())
    stats_0 = resolve_member_stats(req, 0)
    phys_0 = stats_0['physical_damage_bonus'] * 100
    base_atk = _base_attack(razor)
    na_mult = razor_actions.normal_attack_1().multiplier

    # 第 1 次命中：命中本身不吃自己叠出的第 1 层
    res1 = calculate_action(req)
    assert res1.damages[0].non_critical == pytest.approx(_damage_math(stats_0['attack'] * na_mult, phys_0))

    # 限频未就绪时再打不叠层，但已有的 1 层生效（+10% 攻击力）
    req2 = apply_action_result(req, res1)
    res2 = calculate_action(req2)
    expected_1stack = _damage_math((stats_0['attack'] + base_atk * 0.10) * na_mult, phys_0)
    assert res2.damages[0].non_critical == pytest.approx(expected_1stack)
    assert res2.state_events == []

    # 后台 / 未命中 / 战技不叠层
    req_ready = expire_skyrider_greatsword(req2, razor.character.id, 'icd')
    assert calculate_action(req_ready.model_copy(update={'active_index': 1})).state_events == []
    assert calculate_action(req_ready.model_copy(update={'hit': False})).state_events == []
    assert [
        e for e in calculate_action(req_ready.model_copy(update={'action': razor_actions.cast_skill()})).state_events
        if e.key.startswith('skyridergreatsword.')
    ] == []

    # 叠满 4 层（+40% 攻击力），第 5 次仍为 4 层；北斗状态保持 0 层
    cur = req_ready
    for _ in range(4):
        r = calculate_action(cur)
        cur = expire_skyrider_greatsword(apply_action_result(cur, r), razor.character.id, 'icd')
    res_cap = calculate_action(cur)
    expected_4stack = _damage_math((stats_0['attack'] + base_atk * 0.40) * na_mult, phys_0)
    assert res_cap.damages[0].non_critical == pytest.approx(expected_4stack)

    stats_beidou = resolve_member_stats(cur, 1)
    res_beidou = calculate_action(cur.model_copy(update={'caster_index': 1, 'active_index': 1}))
    assert res_beidou.damages[0].non_critical == pytest.approx(
        _damage_math(stats_beidou['attack'] * na_mult, stats_beidou['physical_damage_bonus'] * 100)
    )

    # 6s 到期后层数清零
    req_expired = expire_skyrider_greatsword(cur, razor.character.id, 'stacks')
    assert calculate_action(req_expired).damages[0].non_critical == pytest.approx(
        _damage_math(stats_0['attack'] * na_mult, phys_0)
    )


@pytest.mark.parametrize(('refinement', 'atk_per_stack'), [(1, 0.06), (5, 0.10)])
def test_skyrider_greatsword_battle_icd_and_duration_boundaries(refinement, atk_per_stack):
    razor = _member('razor', 'skyridergreatsword', refinement=refinement)
    stats0 = resolve_member_stats(ActionRequest(
        party=[razor],
        action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    phys0 = stats0['physical_damage_bonus'] * 100
    base_atk = _base_attack(razor)
    na_mult = razor_actions.normal_attack_1().multiplier

    out = simulate_battle(BattleRequest(
        party=[razor],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),  # start@0, hit@25 (0 stacks)
            Wait(frames=315),                         # start@360, hit@385 (1 stack, refreshes to 746)
            ActionCommand(action='normal_attack_1'),
            Wait(frames=316),                         # start@721, hit@746 (expired at 746 -> 0 stacks)
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    normals = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1']
    assert [n.frame for n in normals] == [25, 385, 746]
    assert normals[0].details['amount'] == pytest.approx(_damage_math(stats0['attack'] * na_mult, phys0))
    assert normals[1].details['amount'] == pytest.approx(
        _damage_math((stats0['attack'] + base_atk * atk_per_stack) * na_mult, phys0)
    )
    assert normals[2].details['amount'] == pytest.approx(_damage_math(stats0['attack'] * na_mult, phys0))
