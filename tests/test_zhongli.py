"""钟离：固定数据、岩脊与原岩共鸣、玉璋护盾减抗、突破四、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.zhongli import actions as zl
from gi_simulator.skills.zhongli import mechanics
from gi_simulator.skills.zhongli.definition import SHIELD_NAME
from gi_simulator.skills.zhongli.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.zhongli.models import ZhongliState
from gi_simulator.skills.zhongli.validation import validate_data

ID = 10000030
FIXTURES = Path(__file__).with_name('fixtures') / 'zhongli'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['zhongli']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, hp=None, ascension=6):
    level = {6: 90, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=zl.cast_skill(), party=[
        PartyMember(character=load_character('zhongli', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if hp is not None:
        r.party[0].buffs.append(Buff(name='test HP', flat_hp=hp - resolve_member_stats(r, 0)['hp']))
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('zhongli')
    assert registration.energy_max == 40 and registration.constellation_id == 3001
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert zl.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/zhongli.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('33%', '30%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_press_creates_one_stele_and_replaces_it():
    r, press = step(request(), zl.cast_skill())
    period, = press.periodic_effects
    assert period.effect_id == 'zhongli.stele' and period.snapshot and state(r).steles == 1
    r, again = step(r, zl.cast_skill())
    assert again.periodic_effects[0].effect_id == 'zhongli.stele' and state(r).steles == 1
    _, tick = step(r, zl.cast_resonance())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))


def test_c1_two_steles_alternate():
    r, _ = step(request(1), zl.cast_skill())
    r, second = step(r, zl.cast_skill())
    assert second.periodic_effects[0].effect_id == 'zhongli.stele_2' and state(r).steles == 2
    _, third = step(r, zl.cast_skill())
    assert third.periodic_effects[0].effect_id == 'zhongli.stele'


def test_hold_shield_shred_and_stele_limit():
    r, hold = step(request(hp=40000), zl.cast_skill_hold())
    assert len(hold.damages) == 2
    shred, = [e for e in hold.applied_effects if e.effect_id == 'zhongli.shield']
    assert shred.target == 'enemy' and shred.buff.resistance_shred == pytest.approx(.2)
    from gi_simulator.models.actions import ActionEffects
    effects = ActionEffects()
    mechanics.jade_shield(request(hp=40000), effects, 10, 0)
    shield, = [e for e in effects.emitted_events if isinstance(e, ShieldEvent)]
    assert shield.absorption == pytest.approx(param('combat2', 'param5') + param('combat2', 'param6') * 40000)
    _, again = step(r, zl.cast_skill_hold())
    assert len(again.damages) == 1 and not again.periodic_effects


@pytest.mark.parametrize('action,rate', [(zl.cast_normal(1), 1.39), (zl.cast_skill(), 1.9), (zl.cast_burst(), 33)])
def test_a4_hp_scaling(action, rate):
    _, result = step(request(hp=40000), action)
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx(40000 * rate / 100)
    _, low = step(request(hp=40000, ascension=1), action)
    assert low.damages[0].breakdown.additive_base_damage == 0


def test_c2_burst_shield():
    _, burst = step(request(2), zl.cast_burst())
    assert [e.effect_id for e in burst.applied_effects] == ['zhongli.shield']
    _, plain = step(request(), zl.cast_burst())
    assert not plain.applied_effects


def test_state_roundtrip():
    s = ZhongliState(steles=2, next_stele=1, skill_level=13)
    assert ZhongliState.model_validate_json(s.model_dump_json()) == s
    assert mechanics.max_steles(request(1).party[0]) == 2


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('zhongli'), constellation=cons),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def test_battle_resonance_cadence_and_expiry():
    out = battle([ActionCommand(action='skill'), Wait(frames=2000)])
    assert out.completed, out.error
    ticks = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('地心')]
    # 第 24 帧创造岩脊，之后第 144 帧起每 120 帧共鸣，共 15 次。
    assert ticks[0] == 24 and ticks[1] == 144 and len(ticks) == 16 and ticks[-1] - ticks[1] == 120 * 14
    assert out.final_state['characters'][str(ID)]['steles'] == 0


def test_battle_hold_shred_window():
    out = battle([ActionCommand(action='skill_hold'), Wait(frames=60)])
    assert out.completed, out.error
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('地心')]
    assert hits == [48, 48]
    out = battle([ActionCommand(action='skill_hold'), Wait(frames=200)])
    ticks = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] in ('地心 · 岩脊伤害', '地心 · 共鸣伤害')]
    assert ticks[:2] == [48, 48 + 120]
    assert [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'zhongli.shield']


def test_battle_hold_shield_after_same_frame_hits():
    # gcsim：长按伤害与岩脊初始伤害在第 48 帧先结算，随后才形成玉璋护盾，两段都不吃护盾减抗。
    out = battle([ActionCommand(action='skill_hold'), Wait(frames=200)])
    assert out.completed, out.error
    hits = [e for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('地心')]
    names = [{u['name'] for u in e.details['buff_usages']} for e in hits]
    assert [e.frame for e in hits[:3]] == [48, 48, 168]
    assert SHIELD_NAME not in names[0] | names[1] and SHIELD_NAME in names[2]
    shields = [e.frame for e in out.logs if e.kind == 'reaction_event' and e.details['event'].get('kind') == 'shield']
    assert shields == [48]
    assert out.logs.index(next(e for e in out.logs if e.kind == 'reaction_event'
                               and e.details['event'].get('kind') == 'shield')) > out.logs.index(hits[1])


def test_hold_without_stele():
    # gcsim skill[hold_nostele=1]：只有长按伤害与玉璋护盾，不创造岩脊。
    r, hold = step(request(hp=40000), zl.cast_skill_hold(nostele=True))
    assert len(hold.damages) == 1 and not hold.periodic_effects
    assert state(r).steles == 0
    out = battle([ActionCommand(action='skill_hold[nostele=1]'), Wait(frames=200)])
    assert out.completed, out.error
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('地心')]
    assert hits == [48]
    assert out.final_state['characters'][str(ID)]['steles'] == 0
    assert [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'zhongli.shield']
    with pytest.raises(ValueError, match='does not accept'):
        step(request(), zl.cast_skill_hold().model_copy(update={'params': {'hold': 1}}))


def test_battle_resonance_with_other_constructs():
    """场上每个其他岩元素创造物各再造成一次共鸣伤害；一命的两块岩脊之间不共鸣（gcsim）。"""
    def resonance(out):
        frames = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == '地心 · 共鸣伤害']
        return {f: frames.count(f) for f in frames}
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('zhongli')), PartyMember(character=load_character('albedo'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='albedo'), ActionCommand(action='skill'),
                                   Wait(frames=1900)])], log_mode='full', seed=1))
    assert out.completed, out.error
    isotoma = [e for e in out.logs if e.kind == 'geo_construct' and e.details['construct'] == 'isotoma']
    created, expired = isotoma[0].frame, isotoma[-1].frame
    counts = resonance(out)
    assert counts and all(n == (2 if created <= f < expired else 1) for f, n in counts.items())
    assert any(n == 2 for n in counts.values())
    c1 = battle([ActionCommand(action='skill'), Wait(frames=240), ActionCommand(action='skill'), Wait(frames=600)],
                cons=1)
    assert c1.completed, c1.error
    assert set(resonance(c1).values()) == {1}
