"""久岐忍：固定数据、扣血与草轮、爆发段数、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.health import HealthState
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.kukishinobu import actions as ku
from gi_simulator.skills.kukishinobu import mechanics
from gi_simulator.skills.kukishinobu.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.kukishinobu.models import KukishinobuState
from gi_simulator.skills.kukishinobu.validation import validate_data

ID = 10000065
FIXTURES = Path(__file__).with_name('fixtures') / 'kukishinobu'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['kukishinobu']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ratio=None, mastery=None):
    r = ActionRequest(action=ku.cast_skill(), party=[
        PartyMember(character=load_character('kukishinobu'), constellation=cons),
        PartyMember(character=load_character('nahida'))])
    if mastery is not None:
        r.party[0].buffs.append(Buff(name='test EM', elemental_mastery=mastery - resolve_member_stats(r, 0)['elemental_mastery']))
    if ratio is not None:
        for index, member in enumerate(r.party):
            hp = resolve_member_stats(r, index)['hp']
            r.health_states[member.character.id] = HealthState(current=hp * (ratio if index == 0 else 1), maximum=hp)
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('kukishinobu')
    assert registration.energy_max == 60 and registration.constellation_id == 6501
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ku.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/kukishinobu.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('75%', '70%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


@pytest.mark.parametrize('ratio,after', [(1.0, .7), (.25, .2), (.2, .2)])
def test_skill_hp_cost_floor(ratio, after):
    r, _ = step(request(ratio=ratio), ku.cast_skill())
    health = r.health_states[ID]
    assert health.current / health.maximum == pytest.approx(after)


def test_ring_tick_damage_and_a4_heal():
    r, _ = step(request(mastery=300), ku.cast_skill())
    _, tick = step(r, ku.cast_ring_tick())
    assert tick.damages[0].breakdown.additive_base_damage == pytest.approx(300 * .25)
    hp = resolve_member_stats(r, 0)['hp']
    expected = param('combat2', 'param2') * hp + param('combat2', 'param3') + 300 * .75
    assert tick.healings[0].healing.amount == pytest.approx(expected)


@pytest.mark.parametrize('ratio,hits', [(1.0, 7), (.5, 12)])
def test_burst_hits_by_hp(ratio, hits):
    _, burst = step(request(ratio=ratio), ku.cast_burst())
    assert len(burst.damages) == hits


def test_a1_heal_bonus_and_c4():
    assert '破笼之志' in {b.name for b in collect_character_buffs(request(ratio=.4), 0)}
    assert '破笼之志' not in {b.name for b in collect_character_buffs(request(ratio=.9), 0)}
    r, _ = step(request(4), ku.cast_skill())
    r, hit = step(r, ku.cast_normal(1))
    assert [f.skill.source.key for f in hit.followups] == ['c4_thunder']
    _, again = step(r, ku.cast_normal(2))
    assert not again.followups


def test_state_roundtrip():
    s = KukishinobuState(ring=True, c4_ready=False, c6_active=True)
    assert KukishinobuState.model_validate_json(s.model_dump_json()) == s


def test_battle_ring_cadence_and_low_hp_burst():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kukishinobu')), PartyMember(character=load_character('nahida'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=900), ActionCommand(action='skill'),
                                   ActionCommand(action='burst'), Wait(frames=300)])], log_mode='full'))
    assert out.completed, out.error
    ticks = [e.frame for e in out.logs if e.kind == 'damage' and '越祓草轮伤害' in e.details['skill']]
    assert ticks[:2] == [115, 205]
    bursts = [e for e in out.logs if e.kind == 'damage' and '御咏鸣神刈山祭' in e.details['skill']]
    assert len(bursts) == 7  # 草轮治疗使久岐忍回到半血以上


def test_ring_ticks_on_expiry_frame():
    # 与 gcsim 一致：草轮持续 720 帧，到期当帧的第 8 跳仍结算。
    out = simulate_battle(BattleRequest(party=[dict(character='kukishinobu')],
                                        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=1000)])]))
    assert out.completed, out.error
    ticks = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'ring_tick']
    assert ticks == [113 + 90 * n + 2 for n in range(8)]
