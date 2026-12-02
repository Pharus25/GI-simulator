"""温迪：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import pathlib
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
    calculate_action, load_character, load_weapon, simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.venti import (
    CHARACTER_ID, DEFINITION, VentiState, a4_energy_events, absorb_element, aimed_shot, burst,
    burst_absorb, burst_dot, charged_attack, expire, normal_attack, plunge_attack, skill, trigger_c4,
)

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'venti'


def _member(constellation=0, ascension=6, level=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(character=load_character('venti', level=lvl, ascension=ascension), constellation=constellation)


def _request(action, *, constellation=0, ascension=6, state=None, party=None):
    return ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension)],
        caster_index=0, active_index=0, action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
    )


def test_registration_and_upstream_data():
    reg = character_registration('venti')
    assert reg.key == 'venti'
    assert reg.energy_max == 60
    assert reg.constellation_id == 2201
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)


def test_action_builders_and_talent_upgrades():
    assert len(normal_attack(1, 10)) == 2
    assert len(normal_attack(2, 10)) == 1
    assert len(normal_attack(4, 10)) == 2
    assert len(normal_attack(6, 10)) == 1
    assert aimed_shot(10).element == Element.NONE
    assert charged_attack(10).element == Element.ANEMO
    assert plunge_attack('high', 10).damage_type == 'plunge'
    with pytest.raises(ValueError):
        normal_attack(7, 10)
    with pytest.raises(ValueError):
        plunge_attack('mid', 10)
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13


def test_c1_split_arrows_on_aimed_and_charged():
    c0 = calculate_action(_request(DEFINITION.action('charged_attack', 10), constellation=0))
    c1 = calculate_action(_request(DEFINITION.action('charged_attack', 10), constellation=1))
    assert len(c0.damages) == 1
    assert len(c1.damages) == 3
    assert pytest.approx(c1.damages[1].expected / c1.damages[0].expected) == 0.33
    assert pytest.approx(c1.damages[2].expected / c1.damages[0].expected) == 0.33
    # 物理瞄准射击同样触发一命
    aim_c1 = calculate_action(_request(DEFINITION.action('aimed_shot', 10), constellation=1))
    assert len(aim_c1.damages) == 3
    assert pytest.approx(aim_c1.damages[1].expected / aim_c1.damages[0].expected) == 0.33


def test_c2_skill_res_shred_and_hold_variant():
    tap = calculate_action(_request(skill(10), constellation=2))
    hold = calculate_action(_request(skill(10, hold=True), constellation=2))
    assert hold.damages[0].expected > tap.damages[0].expected
    for res in (tap, hold):
        c2 = [e for e in res.applied_effects if e.effect_id == 'venti.c2']
        assert len(c2) == 1
        assert c2[0].duration == 10
        assert c2[0].buff.elemental_resistance_shred == {Element.ANEMO: pytest.approx(0.12), Element.NONE: pytest.approx(0.12)}


def test_c4_anemo_bonus_and_expiry():
    base = calculate_action(_request(skill(10), constellation=4))
    buffed_req = trigger_c4(_request(skill(10), constellation=4))
    buffed = calculate_action(buffed_req)
    assert buffed.damages[0].expected > base.damages[0].expected
    assert pytest.approx(buffed.damages[0].breakdown.damage_bonus_multiplier - base.damages[0].breakdown.damage_bonus_multiplier) == 0.25
    expired = expire(buffed_req, 'c4')
    assert not expired.character_states[CHARACTER_ID].c4_active


def test_burst_absorb_a4_and_c6_explicit():
    pyro = PartyMember(character=load_character('xiangling'))
    hydro = PartyMember(character=load_character('xingqiu'))
    req = _request(burst(10), constellation=6, party=[_member(constellation=6), pyro, hydro])
    res = calculate_action(req)
    assert res.character_states[CHARACTER_ID].burst_active is True
    req_abs = absorb_element(ActionRequest(
        party=[_member(constellation=6), pyro, hydro], caster_index=0, active_index=0,
        action=burst_absorb(10), character_states=res.character_states), 'pyro')
    assert req_abs.character_states[CHARACTER_ID].burst_absorb == 'pyro'
    # 突破四：恢复温迪与火元素队友各 15 点能量
    ev = a4_energy_events(req_abs)
    assert {e.target_id for e in ev} == {CHARACTER_ID, pyro.character.id}
    assert all(e.amount == 15 for e in ev)
    # 六命：风伤降风抗 20%，转化伤害降对应元素抗性 20%
    dot_res = calculate_action(_request(burst_dot(10), constellation=6))
    c6_anemo = [e for e in dot_res.applied_effects if e.effect_id == 'venti.c6.anemo']
    assert len(c6_anemo) == 1 and c6_anemo[0].buff.elemental_resistance_shred[Element.ANEMO] == pytest.approx(0.2)
    abs_res = calculate_action(req_abs)
    c6_pyro = [e for e in abs_res.applied_effects if e.effect_id == 'venti.c6.pyro']
    assert len(c6_pyro) == 1 and c6_pyro[0].buff.elemental_resistance_shred[Element.PYRO] == pytest.approx(0.2)


def test_battle_skill_tap_hold_particles_and_c4():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('venti'), constellation=4)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=400),
            ActionCommand(action='skill_hold'),
            Wait(frames=200),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert out.completed, out.error
    parts = [e.details['count'] for e in out.logs if e.kind == 'particles_spawn' and e.actor == CHARACTER_ID]
    assert parts == [3, 4]
    # 吃球后触发四命 +25% 风伤，使长按战技享受四命加成
    hits = [e for e in out.logs if e.kind == 'damage' and e.actor == CHARACTER_ID]
    assert len(hits) == 2
    assert hits[1].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(
        hits[0].details['breakdown']['damage_bonus_multiplier'] + 0.25)


def test_battle_burst_ticks_absorption_a4_and_c6():
    # 先由班尼特挂火，再切温迪爆发：应命中 20 次风伤（106..562）、第 178 帧吸收火元素并命中 15 次火伤、第 574 帧给温迪与班尼特各回 15 能。
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('bennett'), constellation=5),
               PartyMember(character=load_character('venti'), constellation=6)],
        equipment_states={'bennett': {'energy': 0}, 'venti': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='venti'),
            ActionCommand(action='burst'),
            Wait(frames=620),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert out.completed, out.error
    dot_hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'burst_dot']
    abs_hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'burst_absorb']
    assert len(dot_hits) == 20
    assert len(abs_hits) == 15
    assert dot_hits[1] - dot_hits[0] == 24
    assert abs_hits[1] - abs_hits[0] == 24
    # 突破四：温迪与班尼特各自获得 15 点能量
    a4_logs = [e for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '暴风之眼']
    assert len(a4_logs) == 2
    assert all(e.details['after'] - e.details['before'] == 15 for e in a4_logs)
