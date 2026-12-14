"""旅行者（风）单元测试：独立算式、显式动作、按帧战斗、空/荧差异、突破与命座、状态不可变性。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.damage import calculate_damage
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import Talents
from gi_simulator.skills.traveler import AETHER_CHARGED_RATIO
from gi_simulator.skills.traveler_anemo.actions import (
    burst_dot,
    cast_burst,
    cast_skill,
    cast_skill_hold,
    skill_initial_cutting,
    skill_initial_storm,
    skill_max_cutting,
    skill_max_storm,
)
from gi_simulator.skills.traveler_anemo.definition import DEFINITION
from gi_simulator.skills.traveler_anemo.mechanics import expire
from gi_simulator.skills.traveler_anemo.models import TravelerAnemoInputs, TravelerAnemoState
from gi_simulator.skills.traveler_anemo.validation import validate_data


def _member(cons: int = 0, asc: int = 6, variant: str | None = None) -> PartyMember:
    ch = load_character('traveleranemo').model_copy(update={'constellation': cons, 'ascension': asc})
    return PartyMember(character=ch, constellation=cons, talents=Talents(normal=10, skill=10, burst=10), variant=variant)


def _skill_param(combat: str, param: str, level: int = 10) -> float:
    return read_json('stats/talents.json', keys=('traveleranemo', combat, param))[level - 1]


def _dmg(character, skill, enemy):
    return calculate_damage(SimulationRequest(character=character, skill=skill, enemy=enemy)).expected


def test_registration_and_data_validation():
    reg = character_registration('traveleranemo')
    assert reg.character_id == 704
    assert reg.constellation_id == 704
    assert reg.energy_max == 60
    assert reg.variants == ('lumine', 'aether')
    validate_data(None)


def test_charged_attack_lumine_vs_aether_multiplier():
    lumine_req = ActionRequest(party=[_member(variant='lumine')], action=DEFINITION.action('charged_attack', 10))
    aether_req = ActionRequest(party=[_member(variant='aether')], action=DEFINITION.action('charged_attack', 10))
    lumine_res = calculate_action(lumine_req)
    aether_res = calculate_action(aether_req)

    p6 = _skill_param('combat1', 'param6', 10) * 100
    p7 = _skill_param('combat1', 'param7', 10) * 100
    expected_h1 = _dmg(
        lumine_req.party[0].character,
        Skill(name='h1', multiplier=p6, element='none', damage_type='charged'),
        lumine_req.enemy,
    )
    expected_h2_lumine = _dmg(
        lumine_req.party[0].character,
        Skill(name='h2l', multiplier=p7, element='none', damage_type='charged'),
        lumine_req.enemy,
    )
    expected_h2_aether = _dmg(
        aether_req.party[0].character,
        Skill(name='h2a', multiplier=p7 * AETHER_CHARGED_RATIO, element='none', damage_type='charged'),
        aether_req.enemy,
    )

    assert lumine_res.damages[0].expected == pytest.approx(expected_h1)
    assert lumine_res.damages[1].expected == pytest.approx(expected_h2_lumine)
    assert aether_res.damages[0].expected == pytest.approx(expected_h1)
    assert aether_res.damages[1].expected == pytest.approx(expected_h2_aether)


def test_a1_explicit_and_battle_variant_frames():
    # 显式动作：ascension >= 1 产生风刃追击，ascension == 0 不产生
    req_a1 = ActionRequest(party=[_member(asc=1)], action=DEFINITION.action('normal_attack_5', 10))
    res_a1 = calculate_action(req_a1)
    assert len(res_a1.followups) == 1
    assert res_a1.followups[0].skill.source.key == 'a1_wind_blade'
    followup_res = calculate_action(make_followup_request(req_a1, res_a1.followups[0]))
    expected_blade = _dmg(
        req_a1.party[0].character,
        Skill(name='blade', multiplier=60.0, element='anemo', damage_type='normal'),
        req_a1.enemy,
    )
    assert followup_res.damages[0].expected == pytest.approx(expected_blade)

    req_no_a1 = ActionRequest(party=[_member(asc=0)], action=DEFINITION.action('normal_attack_5', 10))
    res_no_a1 = calculate_action(req_no_a1)
    assert res_no_a1.followups == []

    # 按帧战斗：空 19 帧，荧 21 帧
    def run_n5(variant: str):
        member = _member(asc=1, variant=variant)
        req = BattleRequest(
            party=[member],
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='traveleranemo'),
                        *[ActionCommand(action='normal') for _ in range(5)],
                    ]
                )
            ],
        )
        return simulate_battle(req)

    lumine_battle = run_n5('lumine')
    aether_battle = run_n5('aether')
    lumine_blade = [log for log in lumine_battle.logs if log.kind == 'damage' and log.details.get('skill') == '裂空之风']
    aether_blade = [log for log in aether_battle.logs if log.kind == 'damage' and log.details.get('skill') == '裂空之风']
    assert len(lumine_blade) == 1 and len(aether_blade) == 1
    lumine_n5 = [log for log in lumine_battle.logs if log.kind == 'damage' and log.details.get('skill') == '异邦铁风 · 五段伤害'][0]
    aether_n5 = [log for log in aether_battle.logs if log.kind == 'damage' and log.details.get('skill') == '异邦铁风 · 五段伤害'][0]
    # 荧 N5 命中帧 14 -> 风刃 21（差 +7 帧）；空 N5 命中帧 25 -> 风刃 19（差 -6 帧）
    assert lumine_blade[0].frame - lumine_n5.frame == 21 - 14
    assert aether_blade[0].frame - aether_n5.frame == 19 - 25


def test_skill_press_and_hold_explicit_and_absorption():
    # 点按：初始爆风
    req_press = ActionRequest(party=[_member()], action=cast_skill())
    res_press = calculate_action(req_press)
    assert len(res_press.damages) == 1
    assert res_press.damages[0].expected == pytest.approx(
        _dmg(req_press.party[0].character, skill_initial_storm(level=10), req_press.enemy)
    )

    # 长按 hold_ticks=6 + 火转化
    req_hold = ActionRequest(
        party=[_member()],
        action=cast_skill_hold(hold_ticks=6),
        character_inputs={704: TravelerAnemoInputs(absorb_element='pyro')},
    )
    res_hold = calculate_action(req_hold)
    assert len(res_hold.damages) == 14
    p1 = _skill_param('combat2', 'param1', 10) * 100
    p2 = _skill_param('combat2', 'param2', 10) * 100
    p4 = _skill_param('combat2', 'param4', 10) * 100
    assert res_hold.damages[0].expected == pytest.approx(
        _dmg(req_hold.party[0].character, skill_initial_cutting(level=10), req_hold.enemy)
    )
    assert res_hold.damages[2].expected == pytest.approx(
        _dmg(req_hold.party[0].character, skill_max_cutting(level=10), req_hold.enemy)
    )
    assert res_hold.damages[6].expected == pytest.approx(
        _dmg(req_hold.party[0].character, skill_max_storm(level=10), req_hold.enemy)
    )
    assert res_hold.damages[7].expected == pytest.approx(
        _dmg(
            req_hold.party[0].character,
            Skill(name='abs_init_cut', multiplier=p1 * 0.25, element='pyro', damage_type='skill'),
            req_hold.enemy,
        )
    )
    assert res_hold.damages[9].expected == pytest.approx(
        _dmg(
            req_hold.party[0].character,
            Skill(name='abs_max_cut', multiplier=p2 * 0.25, element='pyro', damage_type='skill'),
            req_hold.enemy,
        )
    )
    assert res_hold.damages[13].expected == pytest.approx(
        _dmg(
            req_hold.party[0].character,
            Skill(name='abs_max_storm', multiplier=p4 * 0.25, element='pyro', damage_type='skill'),
            req_hold.enemy,
        )
    )

    with pytest.raises(ValueError, match='hold_ticks'):
        calculate_action(ActionRequest(party=[_member()], action=cast_skill_hold(hold_ticks=7)))


def test_skill_hold_battle_timings_particles_and_absorb():
    kaeya = PartyMember(character=load_character('kaeya'))
    traveler = _member()
    req = BattleRequest(
        party=[kaeya, traveler],
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    Swap(actor='kaeya'),
                    ActionCommand(action='skill'),
                    Swap(actor='traveleranemo'),
                    ActionCommand(action=cast_skill_hold(hold_ticks=6)),
                ]
            )
        ],
    )
    res = simulate_battle(req)
    anemo_hits = [
        log for log in res.logs
        if log.kind == 'damage' and log.actor == traveler.character.id and log.details.get('element') == 'anemo'
    ]
    assert len(anemo_hits) == 7
    diffs = [anemo_hits[i + 1].frame - anemo_hits[i].frame for i in range(6)]
    assert diffs == [15, 20, 15, 15, 15, 5]

    skill_particles = [
        log for log in res.logs
        if log.kind == 'particles_spawn' and log.actor == traveler.character.id
    ]
    assert len(skill_particles) == 1
    assert skill_particles[0].details['count'] in (3, 4)

    absorb_hits = [
        log for log in res.logs
        if log.kind == 'damage' and log.actor == traveler.character.id and log.details.get('element') != 'anemo'
    ]
    assert len(absorb_hits) >= 1
    assert {log.details.get('element') for log in absorb_hits} == {'cryo'}


def test_a4_defeat_heal_explicit_and_cooldown_boundary():
    req = ActionRequest(
        party=[_member(asc=4)],
        action=cast_skill(),
        character_inputs={704: TravelerAnemoInputs(enemy_defeated=True)},
    )
    snapshot_before = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snapshot_before
    assert len(res.periodic_effects) == 1
    assert res.periodic_effects[0].effect_id == 'traveleranemo.a4_heal'
    assert res.periodic_effects[0].duration == 5.0
    assert res.periodic_effects[0].interval == 1.0
    assert any(e.key == 'traveleranemo.a4_cd' and e.duration == 5.0 for e in res.state_events)

    # 冷却中再次击败不触发
    next_req = apply_action_result(req, res)
    next_req = next_req.model_copy(update={'character_inputs': {704: TravelerAnemoInputs(enemy_defeated=True)}})
    res_cd = calculate_action(next_req)
    assert res_cd.periodic_effects == []

    # 冷却到期后可再次触发
    expired_req = expire(next_req, 'a4_cd')
    res_after_cd = calculate_action(expired_req)
    assert len(res_after_cd.periodic_effects) == 1

    # 未突破 4 不触发
    req_no_a4 = ActionRequest(
        party=[_member(asc=3)],
        action=cast_skill(),
        character_inputs={704: TravelerAnemoInputs(enemy_defeated=True)},
    )
    assert calculate_action(req_no_a4).periodic_effects == []


def test_c2_er_stat_mod_and_c3_c5_upgrades():
    req_c1 = ActionRequest(party=[_member(cons=1)], action=cast_skill())
    req_c2 = ActionRequest(party=[_member(cons=2)], action=cast_skill())
    er_c1 = resolve_member_stats(req_c1, 0)['energy_recharge']
    er_c2 = resolve_member_stats(req_c2, 0)['energy_recharge']
    assert er_c2 - er_c1 == pytest.approx(0.16)

    req_c3 = ActionRequest(party=[_member(cons=3)], action=cast_burst())
    res_c3 = calculate_action(req_c3)
    expected_burst = _dmg(req_c3.party[0].character, burst_dot(level=13, level_mode='final'), req_c3.enemy)
    assert res_c3.damages[0].expected == pytest.approx(expected_burst)

    req_c5 = ActionRequest(party=[_member(cons=5)], action=cast_skill())
    res_c5 = calculate_action(req_c5)
    expected_skill = _dmg(req_c5.party[0].character, skill_initial_storm(level=13, level_mode='final'), req_c5.enemy)
    assert res_c5.damages[0].expected == pytest.approx(expected_skill)


def test_burst_snapshot_and_c6_res_shred():
    req_c5 = ActionRequest(
        party=[_member(cons=5)],
        action=cast_burst(),
        character_inputs={704: TravelerAnemoInputs(absorb_element='pyro')},
    )
    res_c5 = calculate_action(req_c5)
    assert not any(e.effect_id.startswith('traveleranemo.c6') for e in res_c5.applied_effects)

    req_c6 = ActionRequest(
        party=[_member(cons=6)],
        action=cast_burst(),
        character_inputs={704: TravelerAnemoInputs(absorb_element='pyro')},
    )
    res_c6 = calculate_action(req_c6)
    shred_ids = {e.effect_id for e in res_c6.applied_effects}
    assert shred_ids == {'traveleranemo.c6.anemo', 'traveleranemo.c6.pyro'}

    # 按帧战斗验证爆发施放时锁面板
    traveler = _member()
    bennett = PartyMember(character=load_character('bennett'), constellation=6)
    res_base = simulate_battle(
        BattleRequest(
            party=[traveler],
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='traveleranemo'),
                        ActionCommand(action=cast_burst()),
                        Wait(frames=350),
                    ]
                )
            ],
        )
    )
    res_after = simulate_battle(
        BattleRequest(
            party=[traveler, bennett],
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='traveleranemo'),
                        ActionCommand(action=cast_burst()),
                        Swap(actor='bennett'),
                        ActionCommand(action='burst'),
                        Wait(frames=350),
                    ]
                )
            ],
        )
    )
    base_tornado = [
        log for log in res_base.logs
        if log.kind == 'damage' and log.details.get('skill') == '风息激荡 · 龙卷风伤害'
    ]
    after_tornado = [
        log for log in res_after.logs
        if log.kind == 'damage' and log.details.get('skill') == '风息激荡 · 龙卷风伤害'
    ]
    assert len(base_tornado) == 9 and len(after_tornado) == 9
    assert [round(log.details['amount'], 4) for log in base_tornado] == [
        round(log.details['amount'], 4) for log in after_tornado
    ]
