"""希诺宁：固定数据、夜魂加持与刃轮巡猎、源音采样、豹烈律动、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Skill, Swap, Wait,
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
    s = XilonenState(blessing=True, nightsoul=62.5, samplers=True, skill_level=13, a1_ready=False, a4_defense=True,
                     c4={10000089: 3}, c6=True, c6_ready=False, blessing_expiring=True)
    assert XilonenState.model_validate_json(s.model_dump_json()) == s
    with pytest.raises(ValueError, match='Gift of Blossoms'):
        XilonenState(c4={10000089: 7})


def defense(r):
    return mechanics.live_defense(r)


def test_c4_gift_of_blossoms():
    r, _ = step(request(4, party=('kaedeharakazuha', 'xingqiu', 'bennett')), xl.cast_skill())
    assert state(r).c4 == {m.character.id: 6 for m in r.party}
    kazuha = r.party[1].character.id
    hit = Skill(name='probe', multiplier=100, element='anemo', damage_type='normal')
    r, out = step(r, hit, caster_index=1, active_index=1)
    assert out.damages[0].breakdown.additive_base_damage == pytest.approx(.65 * defense(r))
    assert state(r).c4[kazuha] == 5 and state(r).c4[ID] == 6
    # 只计普攻、重击、下落攻击；战技、元素反应伤害不消耗。
    r, out = step(r, hit.model_copy(update={'damage_type': 'skill'}), caster_index=1, active_index=1)
    assert out.damages[0].breakdown.additive_base_damage == 0 and state(r).c4[kazuha] == 5
    for _ in range(5):
        r, _ = step(r, hit.model_copy(update={'damage_type': 'charged'}), caster_index=1, active_index=1)
    assert state(r).c4[kazuha] == 0
    r, out = step(r, hit, caster_index=1, active_index=1)
    assert out.damages[0].breakdown.additive_base_damage == 0
    r3, _ = step(request(3), xl.cast_skill())
    assert state(r3).c4 == {}
    assert mechanics.expire_xilonen(r, 'c4').character_states[ID].c4 == {}


def test_c6_flat_damage_only_on_nightsoul_normal_and_plunge():
    r, _ = step(request(6), xl.cast_skill())
    effects = ActionEffects()
    assert mechanics.grant_c6(r, effects) and state(r).c6 and not state(r).c6_ready
    assert [(e.key, e.operation, e.duration) for e in effects.state_events] == [
        ('xilonen.c6', 'refresh', 5), ('xilonen.c6_icd', 'refresh', 15), ('xilonen.blessing', 'extend', 5)]
    assert not mechanics.grant_c6(r, ActionEffects())
    r, roller = step(r, xl.cast_roller(1))
    # 四命荣花之赐也作用于希诺宁自己的普攻。
    assert roller.damages[0].breakdown.additive_base_damage == pytest.approx(3.65 * defense(r))
    r, _ = step(r, xl.cast_skill_exit())
    assert not state(r).c6 and not state(r).c6_ready
    assert not mechanics.grant_c6(step(request(5), xl.cast_skill())[0], ActionEffects())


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


def starts(out):
    return [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == ID]


def test_battle_c6_keeps_empty_blessing_and_heals():
    # 两枚转化：第二段刃轮巡猎充满夜魂值后清空；永夜的祝福（第一段刃轮巡猎开始时获得，持续 300 帧）期间夜魂值为 0
    # 也不退出。祝福结束后正在进行的刃轮巡猎打完，下一次普攻是普通的第一段普攻。
    out = battle([ActionCommand(action='skill'), *(ActionCommand(action='normal') for _ in range(14)),
                  Wait(frames=60)], cons=6)
    assert out.completed, out.error
    actions = [a for _, a in starts(out)]
    assert actions == ['skill', *[f'roller_attack_{n}' for n in (1, 2, 3, 4, 1, 2, 3, 4, 1)],
                       'normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_1', 'normal_attack_2']
    first = starts(out)[1][0]
    heals = sorted({e.frame for e in out.logs if e.kind == 'healing' and e.actor == ID})
    assert heals == [first + 90, first + 180, first + 270]
    boosted = [e for e in out.logs if e.kind == 'damage' and e.actor == ID
               and e.details['breakdown']['additive_base_damage'] > 0]
    # 第 9 段刃轮巡猎在祝福结束后命中，不再提高伤害。
    assert len(boosted) == 8 and all(e.frame < first + 300 for e in boosted)
    final = out.final_state['characters'][str(ID)]
    assert not final['blessing'] and not final['c6'] and not final['c6_ready']


def test_battle_blessing_exit_resets_combo_to_three_hits():
    # 夜魂值充满后清空（无六命）：下一次普攻开始前退出加持，之后按普通状态的三段循环。
    out = battle([ActionCommand(action='skill'), *(ActionCommand(action='normal') for _ in range(6)), Wait(frames=60)])
    assert out.completed, out.error
    assert [a for _, a in starts(out)] == ['skill', 'roller_attack_1', 'roller_attack_2', 'normal_attack_1',
                                           'normal_attack_2', 'normal_attack_3', 'normal_attack_1']


def test_battle_dash_consumes_nightsoul():
    # gcsim：夜魂加持中冲刺消耗 5 点，冲刺中跳跃再消耗 20 点（另有每 6 帧 0.5 点的持续消耗）。
    out = battle([ActionCommand(action='skill'), ActionCommand(action='dash'), ActionCommand(action='jump'),
                  Wait(frames=1)], party=ANEMO_TEAM)
    assert out.completed, out.error
    assert [a for _, a in starts(out)] == ['skill', 'dash', 'jump']
    points = {e.frame: e.details['after']['nightsoul'] for e in out.logs if e.kind == 'state_change' and e.actor == ID}
    assert points[12] == 44 and points[18] == pytest.approx(44 - .5 - 5) and points[24] == pytest.approx(44 - 1 - 25)


def test_battle_c2_geo_sampler_uses_skill_level_before_cast():
    # 二命岩元素采样从开场起生效，施放战技之前也按三命后的战技等级（13 级）计算减抗。
    out = battle([Wait(frames=30)], party=ANEMO_TEAM, cons=3)
    assert out.completed, out.error
    assert out.final_state['characters'][str(ID)]['skill_level'] == 13
