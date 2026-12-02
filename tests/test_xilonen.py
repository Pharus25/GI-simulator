"""希诺宁：固定数据、夜魂加持与刃轮巡猎、源音采样、豹烈律动、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import NightsoulBurstEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.xilonen import actions as xl
from gi_simulator.skills.xilonen import mechanics
from gi_simulator.skills.xilonen.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.xilonen.models import XilonenState
from gi_simulator.skills.xilonen.validation import validate_data

ID = 10000103
FIXTURES = Path(__file__).with_name('fixtures') / 'xilonen'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['xilonen']
HYDRO_TEAM = ('furina', 'xingqiu', 'kaedeharakazuha')
ANEMO_TEAM = ('kaedeharakazuha', 'sucrose', 'furina')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, party=HYDRO_TEAM):
    return ActionRequest(action=xl.cast_skill(), party=[
        PartyMember(character=load_character('xilonen'), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('xilonen')
    assert registration.energy_max == 60 and registration.constellation_id == 10301
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert xl.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/xilonen.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('35点', '30点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


@pytest.mark.parametrize('party,converted,elements', [
    (HYDRO_TEAM, 2, {'hydro', 'geo'}), (('xiangling', 'bennett', 'citlali'), 3, {'pyro', 'cryo'}),
    (ANEMO_TEAM, 1, {'hydro', 'geo'}), (('furina',), 1, {'hydro', 'geo'})])
def test_sampler_conversion(party, converted, elements):
    assert mechanics.samplers(request(party=party)) == (converted, frozenset(elements))


def test_skill_blessing_and_roller():
    r, skill = step(request(), xl.cast_skill())
    assert state(r).blessing and state(r).nightsoul == 45
    assert skill.damages[0].breakdown.scaling_stat.value == 'defense'
    r, roller = step(r, xl.cast_roller(1))
    assert roller.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', 'param10'))
    with pytest.raises(ValueError, match='roller_attack'):
        step(r, xl.cast_normal(1))
    with pytest.raises(ValueError, match='Blade Roller'):
        step(request(), xl.cast_roller(1))
    r, _ = step(r, xl.cast_skill_exit())
    assert not state(r).blessing


def test_a1_nightsoul_gain_max_points_and_a4():
    r, _ = step(request(), xl.cast_skill())
    r, _ = step(r, xl.cast_roller(1))
    assert state(r).nightsoul == 80 and not state(r).a1_ready
    r.character_states[ID].a1_ready = True
    effects = ActionEffects()
    r, _ = step(r, xl.cast_roller(2))
    s = state(r)
    assert s.nightsoul == 0 and s.samplers and not s.a4_ready
    shreds = mechanics.sampler_effects(r, mechanics.samplers(r)[1], 1)
    assert {e.effect_id for e in shreds} == {'xilonen.sampler_geo', 'xilonen.sampler_hydro'}
    assert shreds[0].buff.elemental_resistance_shred[Element.GEO] == pytest.approx(param('combat2', 'param2'))
    mechanics.on_event(r, NightsoulBurstEvent(source_id=10000047), effects)
    assert state(r).a4_defense
    assert collect_character_buffs(r, 0)[0].defense_percent == pytest.approx(.2)


def test_a1_damage_bonus_with_few_conversions():
    r, _ = step(request(party=ANEMO_TEAM), xl.cast_skill())
    _, roller = step(r, xl.cast_roller(1))
    base, _ = step(request(), xl.cast_skill())
    _, plain = step(base, xl.cast_roller(1))
    assert roller.damages[0].breakdown.damage_bonus_multiplier - plain.damages[0].breakdown.damage_bonus_multiplier \
        == pytest.approx(.3)


def test_burst_rhythms():
    _, heal = step(request(), xl.cast_burst())
    assert len(heal.damages) == 1 and heal.periodic_effects[0].effect_id == 'xilonen.rhythm'
    _, beats = step(request(party=ANEMO_TEAM), xl.cast_burst())
    assert len(beats.damages) == 3 and not beats.periodic_effects
    assert beats.damages[1].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param5'))


def test_c2_buffs():
    r = request(2, party=('furina', 'xingqiu', 'zhongli'))
    r.character_states[ID] = XilonenState(samplers=True)
    assert [b.damage_bonus for b in collect_character_buffs(r, 3) if b.name == '献予灼原的五重奏'] == [pytest.approx(.5)]
    assert [b.hp_percent for b in collect_character_buffs(r, 1) if b.name == '献予灼原的五重奏'] == [pytest.approx(.45)]


def test_state_roundtrip():
    s = XilonenState(blessing=True, nightsoul=62.5, samplers=True, skill_level=13, a1_ready=False, a4_defense=True)
    assert XilonenState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, party=HYDRO_TEAM, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xilonen'), constellation=cons),
               *(PartyMember(character=load_character(k)) for k in party)],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1, auto_nightsoul_burst=False))


def test_battle_max_points_samplers_and_cooldown():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal'),
                  Wait(frames=100), Swap(actor='furina'), Wait(frames=60)])
    assert out.completed, out.error
    starts = [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID]
    assert starts == ['skill', 'roller_attack_1', 'roller_attack_2']
    shred = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'xilonen.sampler_hydro']
    assert shred
    final = out.final_state['characters'][str(ID)]
    assert not final['blessing'] and final['samplers'] and final['a4_defense'] and not final['a4_ready']


def test_battle_blessing_drains_and_cooldown_starts_at_exit():
    out = battle([ActionCommand(action='skill'), Wait(frames=600), ActionCommand(action='skill')])
    # 45 点夜魂值每 6 帧消耗 0.5 点，第 540 帧耗尽；战技冷却从结束时起算 7 秒。
    assert not out.completed and out.error == 'xilonen.skill cooldown: ready at frame 960'
    assert not out.final_state['characters'][str(ID)]['blessing']


def test_battle_blessing_high_plunge():
    # gcsim：夜魂加持中的高空下落为夜魂性质的岩元素伤害（命中第 50 帧，接普攻 55 帧），下坠期间伤害第 33 帧；
    # 加持中不能低空下落。
    out = battle([ActionCommand(action='skill'), ActionCommand(action='plunge_collision'),
                  ActionCommand(action='high_plunge'), ActionCommand(action='normal'), Wait(frames=60)])
    assert out.completed, out.error
    starts = {e.details['action']: e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ID}
    plunge = starts['high_plunge']
    # 两次命中把夜魂值充到 90 点（突破一），清空后加持结束，之后是普通的第一段普攻。
    assert starts['normal_attack_1'] == plunge + 55
    hits = [(e.frame - plunge, e.details['element']) for e in out.logs if e.kind == 'damage' and e.actor == ID
            and e.details.get('action') in ('plunge_collision', 'high_plunge')]
    assert hits == [(33, 'geo'), (50, 'geo')]
    out = battle([ActionCommand(action='skill'), ActionCommand(action='low_plunge')])
    assert not out.completed and 'low_plunge' in out.error
    out = battle([ActionCommand(action='high_plunge'), Wait(frames=80)])
    assert out.completed, out.error
    hit, = [e for e in out.logs if e.kind == 'damage' and e.actor == ID]
    assert hit.frame == 50 and hit.details['element'] == 'none'
