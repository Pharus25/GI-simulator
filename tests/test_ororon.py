"""欧洛伦：固定数据、宿灵球与超音灵眼、夜魂值与显象超感、灵相之印、命座与按帧战斗；夜魂性质伤害标记。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import NightsoulBurstEvent, NightsoulConsumeEvent, ReactionEvent
from gi_simulator.skills.chasca import actions as chasca
from gi_simulator.skills.citlali.definition import DEFINITION as CITLALI
from gi_simulator.skills.mavuika.definition import DEFINITION as MAVUIKA
from gi_simulator.skills.ororon import actions as oro
from gi_simulator.skills.ororon import mechanics
from gi_simulator.skills.ororon.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.ororon.models import OroronState
from gi_simulator.skills.ororon.validation import validate_data

ID = 10000105
CHASCA = 10000104
BENNETT = 10000032
FIXTURES = Path(__file__).with_name('fixtures') / 'ororon'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['ororon']
TEAM = ('ororon', 'chasca', 'bennett', 'citlali')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def party(cons=0):
    return [PartyMember(character=load_character(k), constellation=cons if k == 'ororon' else 0) for k in TEAM]


def request(cons=0, **state):
    r = ActionRequest(action=oro.cast_skill(), party=party(cons))
    r.character_states[ID] = OroronState(**state)
    return r


def step(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def reasons(result):
    return [f.reason for f in result.followups]


# ---- 数据 ------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('ororon')
    assert registration.energy_max == 60 and registration.constellation_id == 10501
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])
    # 三命提升爆发、五命提升战技。
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert oro.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_hypersense_components_and_nightsoul_flags():
    assert oro.damage('hypersense').multiplier == pytest.approx(1.6)
    assert oro.damage('c6_hypersense').multiplier == pytest.approx(3.2)
    assert oro.damage('hypersense').damage_type is None
    assert all(oro.damage(k).nightsoul for k in ('skill', 'burst', 'soundwave', 'hypersense'))
    assert not oro.damage('normal_attack_1').nightsoul and not oro.damage('charged_attack').nightsoul
    # 通用标记：纳塔角色夜魂加持中的攻击具有夜魂性质，普通形态的攻击没有。
    assert CITLALI.damage('skill').nightsoul and not CITLALI.damage('normal_attack_1').nightsoul
    assert MAVUIKA.damage('bike_attack_1').nightsoul and not MAVUIKA.damage('normal_attack_1').nightsoul
    assert chasca.damage('shadowhunt_shell').nightsoul and chasca.damage('c2_blast').nightsoul
    assert chasca.damage('shining_shell').model_copy(update={'name': 'x'}).nightsoul


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/ororon.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('160%', '150%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


# ---- 显式动作 --------------------------------------------------------------------------------

def test_skill_window_seal_and_c1_mark():
    r, result = step(request(cons=1), oro.cast_skill())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    s = state(r)
    assert s.gain_window and s.gain_count == 0 and s.seal and s.seal_count == 0 and s.night_mark
    _, plain = step(request(), oro.cast_skill())
    assert not state(apply_action_result(request(), plain)).night_mark


def test_nightsoul_burst_and_hit_gains():
    r = request()
    effects = mechanics.ActionEffects()
    mechanics.on_event(r, NightsoulBurstEvent(source_id=CHASCA), effects)
    assert state(r).nightsoul == 40
    state(r).nightsoul = 70
    mechanics.on_event(r, NightsoulBurstEvent(source_id=CHASCA), effects)
    assert state(r).nightsoul == 80  # 上限 80 点


def test_party_nightsoul_damage_triggers_hypersense():
    # 恰斯卡夜魂加持中的长按：焕光追影弹（雷）命中时欧洛伦获得 5 点，夜魂性质伤害触发显象超感（每次 1.8 秒）。
    r = request(nightsoul=12, gain_window=True)
    r, _ = step(r, chasca.cast_skill(), caster=1)
    s = state(r)
    assert reasons(_) == ['显象超感'] and s.blessing and not s.hypersense_ready and s.nightsoul == 2
    r, result = step(r, chasca.cast_volley(), caster=1)
    assert '显象超感' not in reasons(result)
    assert state(r).gain_count == 1 and state(r).nightsoul == 7  # 每 0.3 秒一次，本次长按只计一次
    # 限频到期后：首发焕光追影弹（雷）先获得 5 点（7 → 12），再触发显象超感消耗 10 点。
    r = mechanics.expire_ororon(mechanics.expire_ororon(r, 'hypersense'), 'gain')
    r, result = step(r, chasca.cast_volley(), caster=1)
    assert state(r).gain_count == 2 and state(r).nightsoul == pytest.approx(2)
    assert reasons(result).count('显象超感') == 1


def test_hypersense_requires_points_ascension_and_reactions():
    r = request(nightsoul=9)
    effects = mechanics.ActionEffects()
    assert not mechanics.trigger_hypersense(r, effects, 'test')
    r = request(nightsoul=20)
    mechanics.on_event(r, ReactionEvent(source_id=BENNETT, reaction='electro_charged', elements=['hydro', 'electro']),
                       effects)
    assert state(r).nightsoul == 10 and state(r).blessing
    assert [type(e) for e in effects.emitted_events] == [NightsoulConsumeEvent]
    assert [f.skill.source.key for f in effects.followups] == ['hypersense']
    low = ActionRequest(action=oro.cast_skill(), party=[
        PartyMember(character=load_character('ororon', level=20, ascension=0)),
        *(PartyMember(character=load_character(k)) for k in TEAM[1:])])
    low.character_states[ID] = OroronState(nightsoul=50)
    assert not mechanics.trigger_hypersense(low, mechanics.ActionEffects(), 'test')


def test_hypersense_c1_bonus_only_on_marked_enemy():
    r = request(cons=1)
    _, plain = step(r, oro.damage('hypersense'))
    marked = request(cons=1, night_mark=True)
    _, boosted = step(marked, oro.damage('hypersense'))
    assert boosted.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(
        plain.damages[0].breakdown.damage_bonus_multiplier + .5)
    _, c6 = step(request(cons=6, night_mark=True), oro.damage('c6_hypersense'))
    assert c6.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(plain.damages[0].breakdown.damage_bonus_multiplier)


def test_seal_restores_energy_to_active_and_ororon():
    r = request(seal=True)
    r, result = step(r, _bennett_normal(), caster=2)
    energy = [(e.target_id, e.amount) for e in result.energy_events if e.reason == '灵相之印']
    assert energy == [(BENNETT, 3), (ID, 3)]
    assert state(r).seal_count == 1 and not state(r).seal_ready
    r, result = step(r, _bennett_normal(), caster=2)
    assert not [e for e in result.energy_events if e.reason == '灵相之印']  # 1 秒一次
    for _ in range(2):
        r = mechanics.expire_ororon(r, 'seal_cd')
        r, result = step(r, _bennett_normal(), caster=2)
    assert state(r).seal_count == 3 and not state(r).seal
    # 欧洛伦自己在场时只为自己恢复一次。
    r, result = step(request(seal=True), oro.cast_normal(1))
    assert [(e.target_id, e.amount) for e in result.energy_events if e.reason == '灵相之印'] == [(ID, 3)]


def _bennett_normal():
    from gi_simulator.skills.bennett.definition import DEFINITION as BENNETT_DEFINITION
    return BENNETT_DEFINITION.action('normal_attack_1')


def test_burst_c2_c4_c6():
    r, result = step(request(cons=6), oro.cast_burst())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13))  # 三命 +3 级
    assert [p.effect_id for p in result.periodic_effects] == ['ororon.oculus']
    assert result.periodic_effects[0].duration == pytest.approx(9)
    assert reasons(result) == ['致深泉的颂赞']
    assert [e.amount for e in result.energy_events if e.reason == '如夜风的谜烟'] == [8]
    s = state(r)
    assert s.c2_active and s.c6_stacks == 1
    buffs = mechanics.collect_buffs(r, 0)
    assert {b.name for b in buffs} == {'藏蜜酒的王蜂·灵式超感', '致深泉的颂赞'}
    # 六命加成只给当前场上角色。
    r = r.model_copy(update={'active_index': 2})
    assert [b.attack_percent for b in mechanics.collect_buffs(r, 2)] == [pytest.approx(.1)]
    assert [b.name for b in mechanics.collect_buffs(r, 0)] == ['藏蜜酒的王蜂·灵式超感']
    _, tick = step(request(), oro.cast_soundwave())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))


def test_expiry_and_roundtrip():
    r = request(blessing=True, hypersense_ready=False, gain_window=True, gain_ready=False, seal=True,
                seal_ready=False, night_mark=True, c2_active=True, c6_stacks=2)
    for key in mechanics.EXPIRY_KEYS:
        r = mechanics.expire_ororon(r, key)
    assert state(r) == OroronState(c6_stacks=1)
    with pytest.raises(ValueError, match='Unknown'):
        mechanics.expire_ororon(r, 'missing')
    s = OroronState(nightsoul=33.5, seal=True, c6_stacks=3)
    assert OroronState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 --------------------------------------------------------------------------------

def battle(steps, cons=0, seed=5):
    return simulate_battle(BattleRequest(party=party(cons), damage_mode='expected', seed=seed,
                                         rotations=[Rotation(steps=steps)]))


def starts(result, action, actor=ID):
    return [log.frame for log in result.logs if log.kind == 'action_start' and log.actor == actor
            and log.details.get('action') == action]


@pytest.mark.parametrize('cons, interval, count', [(0, 60, 8), (4, 45, 11)])
def test_battle_oculus_ticks(cons, interval, count):
    result = battle([ActionCommand(action='burst'), Wait(frames=600)], cons=cons)
    assert result.completed, result.error
    assert starts(result, 'soundwave') == [interval * (i + 1) for i in range(count)]


def test_battle_skill_particles_cooldown_and_hypersense_delay():
    result = battle([ActionCommand(action='skill'), Wait(frames=120)])
    assert result.completed, result.error
    assert result.final_state['cooldowns'][f'{ID}.skill'] == 14 + 900
    spawns = [log for log in result.logs if log.kind == 'particles_spawn' and log.actor == ID]
    assert [(log.frame, log.details['count']) for log in spawns] == [(41, 3)]
    # 宿灵球伤害触发夜魂迸发（+40 点），恰斯卡突破四的流焰追影弹（夜魂性质）60 帧后命中，触发显象超感，12 帧后命中。
    shell = starts(result, 'burning_shell', CHASCA)
    assert starts(result, 'hypersense') == [shell[0] + 60 + 12]


def test_battle_c6_stacks_expire_independently():
    steps = [ActionCommand(action='burst'), Wait(frames=200), ActionCommand(action='skill'), Wait(frames=700)]
    result = battle(steps, cons=6)
    assert result.completed, result.error
    refresh = [log.frame for log in result.logs if log.kind == 'state' and log.actor == ID
               and log.details.get('key') == 'ororon.c6']
    assert refresh and refresh[0] == 0
    assert result.final_state['characters'][str(ID)]['c6_stacks'] == 0
