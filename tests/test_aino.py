"""爱诺：固定数据、妙思捕手、冷静一下鸭、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.aino import actions as a
from gi_simulator.skills.aino import mechanics
from gi_simulator.skills.aino.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.aino.mechanics import expire_aino
from gi_simulator.skills.aino.models import AinoState
from gi_simulator.skills.aino.validation import validate_data

ID = 10000121
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'aino'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['aino']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, party=('xingqiu',), mastery=None):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=a.cast_skill(), party=[
        PartyMember(character=load_character('aino', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    if mastery is not None:
        r.party[0].buffs.append(Buff(name='test EM', elemental_mastery=mastery - resolve_member_stats(r, 0)['elemental_mastery']))
    return r


def gleaming(cons=0, **kwargs):
    return request(cons, party=('ineffa', 'xingqiu'), **kwargs)


def step(r, action, *, caster=0, active=None, **kwargs):
    active = caster if active is None else active
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': active, 'hit': True,
                                        **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('aino')
    assert registration.energy_max == 50 and registration.constellation_id == 12101
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = a.damage(key, level=level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.HYDRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/aino.json'
    data = json.loads(path.read_text())
    data['c1']['description'] = data['c1']['description'].replace('80点', '100点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c1'):
        validate_data(tmp_path)


def test_moonsign_member_without_lunar_variants():
    context, = mechanics.reaction_capabilities(request())
    assert context.moonsign_members == {ID} and not context.enabled_variants


# ---- 战技与爆发 ----------------------------------------------------------------------------

def test_skill_two_hits():
    _, result = step(request(), a.cast_skill())
    assert [d.breakdown.skill_multiplier for d in result.damages] == [
        pytest.approx(param('combat2', 'param1')), pytest.approx(param('combat2', 'param2'))]


@pytest.mark.parametrize('gleam,ascension,key', [(False, 6, 'bullet_tick'), (True, 6, 'gleam_bullet_tick'),
                                                 (True, 0, 'bullet_tick')])
def test_burst_bullets_follow_gleam(gleam, ascension, key):
    r = gleaming(ascension=ascension) if gleam else request(ascension=ascension)
    r, burst = step(r, a.cast_burst())
    period, = burst.periodic_effects
    assert period.action.key == key and state(r).duck_active
    _, tick = step(r, a.cast_bullet(gleam=key.startswith('gleam')))
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    with pytest.raises(ValueError, match='Ducky'):
        step(expire_aino(r, 'duck'), a.cast_bullet())


def test_a4_adds_half_mastery_to_burst_damage():
    r, _ = step(request(mastery=400), a.cast_burst())
    _, tick = step(r, a.cast_bullet())
    low, _ = step(request(ascension=1, mastery=400), a.cast_burst())
    _, plain = step(low, a.cast_bullet())
    assert tick.damages[0].breakdown.additive_base_damage == pytest.approx(200)
    assert plain.damages[0].breakdown.additive_base_damage == 0
    _, skill = step(request(mastery=400), a.cast_skill())
    assert skill.damages[0].breakdown.additive_base_damage == 0


# ---- 命座 ------------------------------------------------------------------------------------

def test_c1_mastery_for_aino_and_active_member():
    r, result = step(request(1), a.cast_skill())
    assert state(r).c1_active and ('aino.c1', 15) in {(e.key, e.duration) for e in result.state_events}
    names = lambda req, i: {b.name: b for b in collect_character_buffs(req, i)}
    assert names(r, 0)['灰与力场的平衡理论'].elemental_mastery == 80
    assert '灰与力场的平衡理论' not in names(r, 1)
    swapped = r.model_copy(update={'active_index': 1})
    assert names(swapped, 1)['灰与力场的平衡理论'].elemental_mastery == 80
    assert not state(step(request(0), a.cast_skill())[0]).c1_active


def test_c2_extra_bullet_from_active_member_hits():
    r, _ = step(request(2, mastery=300), a.cast_burst())
    from gi_simulator.skills.xingqiu import actions as xq
    r, hit = step(r, xq.cast_skill(), caster=1)
    followup, = [x for x in hit.followups if x.source_id == ID]
    assert followup.skill.source.key == 'c2_bullet' and followup.skill.multiplier == pytest.approx(.25)
    assert ('aino.c2_icd', 5) in {(e.key, e.duration) for e in hit.state_events}
    _, again = step(r, xq.cast_skill(), caster=1)
    assert not [x for x in again.followups if x.source_id == ID]
    # 爱诺在场时不触发。
    r2, _ = step(request(2), a.cast_burst())
    _, own = step(r2, a.cast_skill())
    assert not own.followups


def test_c2_bullet_damage_adds_mastery_and_a4():
    r, _ = step(request(2, mastery=300), a.cast_burst())
    r = r.model_copy(deep=True, update={'active_index': 1})
    skill = DEFINITION.damage('c2_bullet', level_mode='final')
    result = calculate_action(r.model_copy(update={'action': skill, 'caster_index': 0, 'active_index': 1,
                                                   'cast_type': None}))
    # 二命含一命：施放爆发后爱诺元素精通 +80。精通 100%（二命）+ 50%（突破四）。
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx((300 + 80) * 1.5)


def test_c4_energy_on_skill_hit_with_interval():
    r, result = step(request(4), a.cast_skill())
    assert [e.amount for e in result.energy_events if e.source_id == ID and e.kind == 'direct_energy'] == [10]
    assert ('aino.c4_icd', 10) in {(e.key, e.duration) for e in result.state_events}
    _, again = step(r, a.cast_skill())
    assert not [e for e in again.energy_events if e.kind == 'direct_energy']


def modifiers(r, reaction=Reaction.LUNAR_CHARGED, element='electro'):
    damage = ReactionDamageRequest(reaction=reaction, element=element, origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=XINGQIU)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: c.modifiers[-1] for c in damage.contributors if c.modifiers}


@pytest.mark.parametrize('gleam,bonus', [(False, .15), (True, .35)])
def test_c6_reaction_bonus_for_active_member(gleam, bonus):
    r = gleaming(6) if gleam else request(6)
    r, _ = step(r, a.cast_burst())
    on_field = r.model_copy(update={'active_index': len(r.party) - 1})
    mods = modifiers(on_field)
    assert list(mods) == [XINGQIU] and mods[XINGQIU].damage_bonus == pytest.approx(bonus)
    assert not modifiers(on_field, Reaction.STELLAR_SWIRL, 'cryo')
    assert not modifiers(expire_aino(on_field, 'c6'))


def test_state_validation_and_roundtrip():
    bad = request(0)
    bad.character_states[ID] = AinoState(c6_active=True)
    with pytest.raises(ValueError, match='constellation 6'):
        calculate_action(bad)
    s = AinoState(duck_active=True, burst_level=13, c1_active=True, c2_ready=False)
    assert AinoState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('aino', 'xingqiu'), seed=1):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def bullet_frames(out):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and '水弹伤害' in e.details['skill']]


def test_battle_bullet_cadence():
    out = battle(0, [act('burst'), Wait(frames=1000)])
    assert out.completed, out.error
    frames = bullet_frames(out)
    assert frames[0] == 133 and len(frames) == 10 and frames[1] - frames[0] == 90


def test_battle_gleam_bullets():
    out = battle(0, [act('burst'), Wait(frames=1000)], party=('aino', 'ineffa', 'xingqiu'))
    assert out.completed, out.error
    frames = bullet_frames(out)
    assert frames[0] == 133 and len(frames) == 21 and frames[1] - frames[0] == 42


def test_battle_skill_particles_and_c2_bullets():
    out = battle(2, [act('skill'), act('burst'), Swap(actor='xingqiu'), act('normal'), act('normal'), Wait(frames=400),
                     act('normal')])
    assert out.completed, out.error
    c2 = [e for e in out.logs if e.kind == 'damage' and e.actor == ID and '额外水弹' in e.details['skill']]
    assert len(c2) == 2 and c2[1].frame - c2[0].frame >= 300
