"""艾尔海森：固定数据、琢光镜、草元素转化、光幕攻击、爆发、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.alhaitham import actions as al
from gi_simulator.skills.alhaitham import mechanics
from gi_simulator.skills.alhaitham.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.alhaitham.models import AlhaithamState
from gi_simulator.skills.alhaitham.validation import validate_data

ID = 10000078
FIXTURES = Path(__file__).with_name('fixtures') / 'alhaitham'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['alhaitham']
TEAM = ('nahida', 'fischl', 'kukishinobu')
BUILD = artifacts_from_stats(main_stats=dict(sands='elemental_mastery', goblet='dendro_damage_bonus', circlet='crit_rate'),
                             substats={'elemental_mastery': 80})


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, mirrors=0, ascension=6):
    character = load_character('alhaitham').model_copy(update={'ascension': ascension})
    r = ActionRequest(action=al.cast_skill(), party=[
        PartyMember(character=character, constellation=cons, artifacts=BUILD),
        *(PartyMember(character=load_character(k)) for k in TEAM)])
    mechanics.initialize_state(r)
    r.character_states[ID].mirrors = mirrors
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def mastery(r):
    value = resolve_member_stats(r, 0)['elemental_mastery']
    assert value > 0
    return value


def rules(result, key):
    return [t for t in result.trace if getattr(t, 'mechanism_id', None) == f'character:alhaitham.{key}']


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('alhaitham')
    assert registration.energy_max == 70 and registration.constellation_id == 7801
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert al.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/alhaitham.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('70%', '60%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_skill_mirrors_and_mastery_damage():
    r, skill = step(request(), al.cast_skill())
    assert state(r).mirrors == 2  # 未持有时额外 1 枚
    assert [(e.key, e.operation, e.duration) for e in skill.state_events] == [('alhaitham.mirror', 'refresh', 4)]
    b = skill.damages[0].breakdown
    assert b.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    assert b.additive_base_damage == pytest.approx(param('combat2', 'param2') * mastery(r))
    r, again = step(r, al.cast_skill(hold=True))
    assert state(r).mirrors == 3 and not again.state_events  # 未溢出、未从零开始：不重新计时
    r, overflow = step(r, al.cast_skill())
    assert state(r).mirrors == 3 and [e.key for e in overflow.state_events] == ['alhaitham.mirror']


def test_infusion_only_with_mirrors():
    _, plain = step(request(), al.cast_normal_attack(3))
    assert len(plain.damages) == 2 and not rules(plain, 'infusion')
    _, infused = step(request(mirrors=1), al.cast_charged_attack())
    assert len(infused.damages) == 2 and len(rules(infused, 'infusion')) == 2


@pytest.mark.parametrize('mirrors', [1, 2, 3])
def test_projection_hits_and_a4(mirrors):
    r = request(mirrors=mirrors)
    _, result = step(r, al.cast_projection(mirrors))
    em = mastery(r)
    assert len(result.damages) == mirrors
    b = result.damages[0].breakdown
    assert b.skill_multiplier == pytest.approx(param('combat2', 'param4'))
    assert b.additive_base_damage == pytest.approx(param('combat2', 'param5') * em)
    a4 = [u for u in result.damages[0].buff_usages if u.origin.mechanism_id == 'character:alhaitham.a4']
    assert a4 and a4[0].values['damage_bonus'] == pytest.approx(min(1, em * .001))
    _, low = step(request(mirrors=mirrors, ascension=3), al.cast_projection(mirrors))
    assert not [u for u in low.damages[0].buff_usages if u.origin.mechanism_id == 'character:alhaitham.a4']
    with pytest.raises(ValueError):
        al.cast_projection(0)


@pytest.mark.parametrize('mirrors', [0, 1, 2, 3])
def test_burst_consumes_and_regenerates(mirrors):
    r, burst = step(request(mirrors=mirrors), al.cast_burst())
    assert len(burst.damages) == 4 + 2 * mirrors
    b = burst.damages[0].breakdown
    assert b.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    assert b.additive_base_damage == pytest.approx(param('combat3', 'param2') * mastery(r))
    assert state(r).mirrors == 0 and state(r).burst_mirrors == 3 - mirrors
    r, _ = step(r, al.cast_burst_mirrors())
    assert state(r).mirrors == 3 - mirrors and state(r).burst_mirrors == 0


def test_mirror_decay_explicit():
    r = request(mirrors=2)
    r = mechanics.expire_alhaitham(r, 'mirror')
    assert state(r).mirrors == 1
    r = mechanics.expire_alhaitham(mechanics.expire_alhaitham(r, 'mirror'), 'mirror')
    assert state(r).mirrors == 0


def test_c2_c4_c6():
    r, skill = step(request(cons=2), al.cast_skill())
    stacks = [e for e in skill.applied_effects if e.effect_id.startswith('alhaitham.c2')]
    assert [e.effect_id for e in stacks] == ['alhaitham.c2_0', 'alhaitham.c2_1']
    assert all(e.buff.elemental_mastery == 50 and e.duration == 8 for e in stacks)
    # 四命：消耗 2 枚使其他角色精通 +60；产生 1 枚使艾尔海森草伤 +10%。
    r, burst = step(request(cons=4, mirrors=2), al.cast_burst())
    loss = [e for e in burst.applied_effects if e.effect_id == 'alhaitham.c4_mastery']
    assert sorted(e.target_index for e in loss) == [1, 2, 3] and all(e.buff.elemental_mastery == 60 for e in loss)
    _, gain = step(r, al.cast_burst_mirrors())
    dendro = [e for e in gain.applied_effects if e.effect_id == 'alhaitham.c4_dendro']
    assert len(dendro) == 1 and dendro[0].target_index == 0
    # 六命：爆发后固定产生 3 枚；溢出时获得暴击加成，再次溢出则延长。
    r, _ = step(request(cons=6, mirrors=3), al.cast_burst())
    assert state(r).burst_mirrors == 3
    r, overflow = step(request(cons=6, mirrors=3), al.cast_skill())
    assert state(r).c6 and [e.operation for e in overflow.state_events if e.key == 'alhaitham.c6'] == ['refresh']
    crit = [b for b in mechanics.collect_buffs(r, 0) if b.name == '正理']
    assert len(crit) == 1 and crit[0].crit_rate == pytest.approx(.1) and crit[0].crit_damage == pytest.approx(.7)
    r, again = step(r, al.cast_skill())
    assert [e.operation for e in again.state_events if e.key == 'alhaitham.c6'] == ['extend']
    assert not state(mechanics.expire_alhaitham(r, 'c6')).c6


def test_state_roundtrip_and_bounds():
    s = AlhaithamState(mirrors=3, burst_mirrors=1, c2_slot=2, c6=True)
    assert AlhaithamState.model_validate_json(s.model_dump_json()) == s
    with pytest.raises(ValueError):
        AlhaithamState(mirrors=4)
    with pytest.raises(ValueError):
        initialize = request(cons=0)
        initialize.character_states[ID].c6 = True
        mechanics.initialize_state(initialize)


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0, team=TEAM, party_cons=None):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('alhaitham'), constellation=cons),
               *(PartyMember(character=load_character(k), constellation=(party_cons or {}).get(k, 0)) for k in team)],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def starts(out, action):
    return [e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ID and e.details.get('action') == action]


def damages(out, action):
    return [e for e in out.logs if e.kind == 'damage' and e.actor == ID and e.details.get('action') == action]


def test_battle_projection_trigger_and_gate():
    out = battle([ActionCommand(action=a) for a in ('skill', 'normal_attack_1', 'normal_attack_2', 'normal_attack_3',
                                                    'normal_attack_4', 'normal_attack_5')] + [Wait(frames=60)])
    assert out.completed, out.error
    # 普攻第一段在第 27 + 11 帧命中，触发 2 枚光幕（第 28、37 帧命中）；之后 96 帧内的第二～四段不再触发，
    # 第五段（第 173 帧命中）再次触发。
    assert starts(out, 'projection_2') == [38, 173]
    assert [e.frame for e in damages(out, 'projection_2')][:2] == [38 + 28, 38 + 37]
    assert all(e.details['element'] == 'dendro' for e in damages(out, 'normal_attack_1'))
    pickups = [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert pickups and all(e.details.get('element') == 'dendro' for e in pickups)


def test_battle_a1_charged_attack_adds_mirror():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=60)])
    assert out.completed, out.error
    # 重击第一剑命中时突破一先产生 1 枚（2 → 3），再判定光幕攻击。
    assert starts(out, 'projection_3') == [44 + 19]


def test_battle_decay_and_switch():
    out = battle([ActionCommand(action='skill'), Wait(frames=600)])
    assert out.completed, out.error
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'alhaitham.mirror']
    assert expiries == [15 + 240, 15 + 480]
    assert out.final_state['characters'][str(ID)]['mirrors'] == 0
    out = battle([ActionCommand(action='skill'), Swap(actor='nahida'), Swap(actor='alhaitham'),
                  ActionCommand(action='normal_attack_1'), Wait(frames=30)])
    assert out.completed, out.error
    assert all(e.details['element'] == 'none' for e in damages(out, 'normal_attack_1'))
    assert not starts(out, 'projection_2') and not starts(out, 'projection_1')


def test_battle_burst_hits_and_regeneration():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='burst'), Wait(frames=300)])
    assert out.completed, out.error
    burst = starts(out, 'burst')[0]
    assert [e.frame for e in damages(out, 'burst')] == [burst + 94 + 21 * i for i in range(8)]
    assert out.final_state['characters'][str(ID)]['mirrors'] == 1
    swapped = battle([ActionCommand(action='burst'), Swap(actor='nahida'), Wait(frames=300)])
    assert swapped.completed, swapped.error
    assert len(damages(swapped, 'burst')) == 4
    assert swapped.final_state['characters'][str(ID)]['mirrors'] == 0


def test_battle_c1_reduces_skill_cooldown():
    steps = [ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'), Wait(frames=80)]
    base, c1 = battle(steps), battle(steps, cons=1)
    assert base.completed and c1.completed
    assert (base.final_state['cooldowns'][f'{ID}.skill'] - c1.final_state['cooldowns'][f'{ID}.skill']) == 72


def test_battle_infusion_not_overridden_by_bennett():
    steps = [Swap(actor='bennett'), ActionCommand(action='burst'), Swap(actor='alhaitham'), Wait(frames=60),
             ActionCommand(action='normal_attack_1'), ActionCommand(action='skill'),
             ActionCommand(action='normal_attack_1'), Wait(frames=30)]
    out = battle(steps, team=('bennett', 'nahida', 'kukishinobu'), party_cons={'bennett': 6})
    assert out.completed, out.error
    assert [e.details['element'] for e in damages(out, 'normal_attack_1')] == ['pyro', 'dendro']


def test_battle_short_low_plunge_after_hold_skill():
    # gcsim low_plunge[short=1]：长按战技后的下落攻击命中与衔接帧各提前 20 帧。
    for params, hit, recovery in (('', 38, 49), ('[short=1]', 18, 29)):
        out = battle([ActionCommand(action='skill_hold'), ActionCommand(action=f'low_plunge{params}'),
                      ActionCommand(action='normal_attack_1'), Wait(frames=60)])
        assert out.completed, out.error
        plunge, = starts(out, 'low_plunge')
        assert plunge == 35
        assert [e.frame for e in damages(out, 'low_plunge')] == [plunge + hit]
        assert starts(out, 'normal_attack_1') == [plunge + recovery]
