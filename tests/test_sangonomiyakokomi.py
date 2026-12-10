"""珊瑚宫心海：固定数据、化海月、仪来羽衣、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.health import HealthState
from gi_simulator.skills.kokomi import actions as k
from gi_simulator.skills.kokomi.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.kokomi.mechanics import expire_kokomi, leave_field
from gi_simulator.skills.kokomi.validation import validate_data

ID = 10000054
XQ = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'kokomi'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['sangonomiyakokomi']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, health=None):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=k.cast_skill(), party=[
        PartyMember(character=load_character('sangonomiyakokomi', level=level, ascension=ascension),
                    constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if health is not None:
        r.health_states = health
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def stats(r):
    return resolve_member_stats(r, 0)


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('sangonomiyakokomi')
    assert registration.energy_max == 70 and registration.constellation_id == 5401
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [n for n, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, _, _ = DEFINITION.components[key].rule
    skill = k.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == Element.HYDRO


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/sangonomiyakokomi.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('15%', '20%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_passive_healing_bonus_and_no_crit():
    r = request()
    s = stats(r)
    assert s['healing_bonus'] == pytest.approx(0.25)
    _, n1 = step(r, k.cast_normal_attack(1))
    assert n1.damages[0].effective_crit_rate == 0


# ---- 化海月 ---------------------------------------------------------------------------------

def test_skill_damage_heal_and_snapshotted_period():
    r, skill = step(request(), k.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param3'))
    heal = skill.healings[0]
    assert heal.target_id == ID
    expected = (param('combat2', 'param1') * stats(r)['hp'] + param('combat2', 'param2')) * 1.25
    assert heal.healing.amount == pytest.approx(expected)
    period = skill.periodic_effects[0]
    assert period.effect_id == 'kokomi.jellyfish' and period.snapshot and period.duration == 12
    r, tick = step(r, k.cast_jellyfish_tick())
    assert len(tick.damages) == 1 and len(tick.healings) == 1
    with pytest.raises(ValueError, match='Bake-Kurage'):
        step(expire_kokomi(r, 'jellyfish'), k.cast_jellyfish_tick())


def test_skill_level_and_c5():
    _, skill = step(request(5), k.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param3', 13))


# ---- 仪来羽衣 ---------------------------------------------------------------------------------

def test_burst_scales_hp_and_garment_adds_flat_damage():
    r, burst = step(request(), k.cast_burst())
    hp = stats(r)['hp']
    assert burst.damages[0].breakdown.scaling_stat_value == pytest.approx(hp)
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    assert r.character_states[ID].garment_active
    _, plain = step(request(), k.cast_normal_attack(1))
    _, n1 = step(r, k.cast_normal_attack(1))
    a4 = 0.25 * 0.15 * hp
    assert n1.damages[0].breakdown.additive_base_damage == pytest.approx(param('combat3', 'param4') * hp + a4)
    assert plain.damages[0].breakdown.additive_base_damage == 0
    _, ca = step(r, k.cast_charged_attack())
    assert ca.damages[0].breakdown.additive_base_damage == pytest.approx(param('combat3', 'param5') * hp + a4)
    _, tick = step(r.model_copy(update={'character_states': {**r.character_states}}), k.cast_skill())
    assert tick.damages[0].breakdown.additive_base_damage == pytest.approx(param('combat3', 'param9') * hp)


def test_a4_requires_ascension():
    r, _ = step(request(ascension=1), k.cast_burst())
    hp = stats(r)['hp']
    _, n1 = step(r, k.cast_normal_attack(1))
    assert n1.damages[0].breakdown.additive_base_damage == pytest.approx(param('combat3', 'param4') * hp)


def test_garment_heals_party_once_per_action_and_ends_on_leaving():
    r, _ = step(request(), k.cast_burst())
    _, n1 = step(r, k.cast_normal_attack(1))
    assert {h.target_id for h in n1.healings} == {ID, XQ}
    expected = (param('combat3', 'param2') * stats(r)['hp'] + param('combat3', 'param3')) * 1.25
    assert n1.healings[0].healing.amount == pytest.approx(expected)
    _, missed = step(r, k.cast_normal_attack(1), hit=False)
    assert not missed.healings
    leave_field(r)
    assert not r.character_states[ID].garment_active
    _, after = step(r, k.cast_normal_attack(1))
    assert not after.healings


def test_a1_refreshes_jellyfish_only_when_present():
    r, _ = step(request(), k.cast_skill())
    _, burst = step(r, k.cast_burst())
    assert [p.effect_id for p in burst.periodic_effects] == ['kokomi.jellyfish']
    _, alone = step(request(), k.cast_burst())
    assert not alone.periodic_effects


# ---- 命座 ---------------------------------------------------------------------------------------

def test_c1_extra_fish_on_third_attack():
    r, _ = step(request(1), k.cast_burst())
    _, n3 = step(r, k.cast_normal_attack(3))
    fish = n3.damages[1]
    assert fish.breakdown.skill_multiplier == pytest.approx(0.3)
    assert fish.breakdown.scaling_stat_value == pytest.approx(stats(r)['hp'])
    _, n2 = step(r, k.cast_normal_attack(2))
    assert len(n2.damages) == 1
    _, no_c1 = step(step(request(0), k.cast_burst())[0], k.cast_normal_attack(3))
    assert len(no_c1.damages) == 1


def test_c2_bonus_for_low_health_targets():
    health = {ID: HealthState(current=4000, maximum=10000), XQ: HealthState(current=9000, maximum=10000)}
    r, burst = step(request(2, health=health), k.cast_burst())
    hp = stats(r)['hp']
    r.health_states = health
    _, n1 = step(r, k.cast_normal_attack(1))
    amounts = {h.target_id: h.healing.amount for h in n1.healings}
    assert amounts[ID] - amounts[XQ] == pytest.approx(0.006 * hp * 1.25)
    _, skill = step(request(2, health=health), k.cast_skill())
    _, plain = step(request(1, health=health), k.cast_skill())
    assert skill.healings[0].healing.amount - plain.healings[0].healing.amount == pytest.approx(0.045 * hp * 1.25)


def test_c6_hydro_bonus_after_healing_a_healthy_member():
    r, _ = step(request(6), k.cast_burst())
    r, n1 = step(r, k.cast_normal_attack(1))
    c6 = [e for e in n1.applied_effects if e.effect_id == 'kokomi.c6']
    assert c6 and c6[0].duration == 4 and c6[0].buff.elemental_damage_bonus[Element.HYDRO] == pytest.approx(0.4)
    low = {ID: HealthState(current=1000, maximum=10000), XQ: HealthState(current=1000, maximum=10000)}
    r, _ = step(request(6, health=low), k.cast_burst())
    _, none = step(r, k.cast_normal_attack(1))
    assert not [e for e in none.applied_effects if e.effect_id == 'kokomi.c6']


# ---- 按帧战斗 -------------------------------------------------------------------------------------

def battle(cons, steps, seed=0):
    r = BattleRequest(party=[PartyMember(character=load_character('sangonomiyakokomi'), constellation=cons),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', seed=seed,
                      equipment_states={ID: {'energy': 70}})
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def hits(out, name):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == name]


def test_battle_jellyfish_seven_ticks():
    out = battle(0, [act('skill'), Wait(frames=900)])
    assert out.completed, out.error
    assert hits(out, '海月之誓 · 波纹伤害') == [24, 150, 270, 390, 510, 630, 750]
    heals = [e.frame for e in out.logs if e.kind == 'healing']
    assert heals == [24, 150, 270, 390, 510, 630, 750]
    spawns = [e.frame for e in out.logs if e.kind == 'particles_spawn']
    assert spawns and set(spawns) <= {24, 150, 270, 390, 510, 630, 750}


def test_battle_a1_refresh_extends_jellyfish():
    out = battle(0, [act('skill'), Wait(frames=600), act('burst'), Wait(frames=900)])
    assert out.completed, out.error
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    ticks = hits(out, '海月之誓 · 波纹伤害')
    # 爆发第 46 帧重置为 721 帧：沿原节奏每 120 帧继续跳动，直到新的结束时刻。
    end = burst + 46 + 721
    assert ticks[-1] < end <= ticks[-1] + 120 and ticks[-1] > 750
    assert all(b - a == 120 for a, b in zip(ticks[1:], ticks[2:]))


def test_battle_charged_windup_and_swap_ends_garment():
    out = battle(4, [act('burst'), act('normal'), act('charged_attack'), Swap(actor='xingqiu'), Wait(frames=60)])
    assert out.completed, out.error
    start = {e.details['action']: e.frame for e in out.logs if e.kind == 'action_start'}
    assert hits(out, '水有常形 · 重击伤害') == [start['charged_attack'] + 34]
    energy = [e for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '月摄千川']
    assert len(energy) == 1
    assert not out.final_state['characters'][str(ID)]['garment_active']


def test_battle_c1_fish_hits_with_third_attack():
    out = battle(1, [act('burst'), act('normal'), act('normal'), act('normal')])
    assert out.completed, out.error
    assert hits(out, '海人化羽·决水于溪') == hits(out, '水有常形 · 三段伤害')
