"""菈乌玛：固定数据、霜林圣域、月咏与苍色祷歌、月绽放修正、突破、命座与按帧战斗。"""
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
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest, ReactionDamageResult
from gi_simulator.skills.lauma import actions as la
from gi_simulator.skills.lauma import mechanics
from gi_simulator.skills.lauma.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.lauma.mechanics import expire_lauma
from gi_simulator.skills.lauma.models import LaumaInputs, LaumaState
from gi_simulator.skills.lauma.validation import validate_data

ID = 10000119
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'lauma'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['lauma']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, party=('xingqiu',), mastery=None):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=la.cast_skill(), party=[
        PartyMember(character=load_character('lauma', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    if mastery is not None:
        r.party[0].buffs.append(Buff(name='test EM', elemental_mastery=mastery - resolve_member_stats(r, 0)['elemental_mastery']))
    return r


def gleaming(cons=0, **kwargs):
    return request(cons, party=('aino', 'xingqiu'), **kwargs)


def step(r, action, *, inputs=None, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    if inputs is not None:
        r.character_inputs[ID] = inputs
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def em(r):
    return resolve_member_stats(r, 0)['elemental_mastery']


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('lauma')
    assert registration.energy_max == 60 and registration.constellation_id == 11901
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    skill = la.damage(key, level=level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type and skill.element == Element.DENDRO


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/lauma.json'
    data = json.loads(path.read_text())
    data['passive3']['description'] = data['passive3']['description'].replace('0.0175%', '0.02%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive3'):
        validate_data(tmp_path)


def test_capabilities_enable_lunar_bloom():
    context, = mechanics.reaction_capabilities(request())
    assert context.enabled_variants == {Reaction.LUNAR_BLOOM} and context.moonsign_members == {ID}


# ---- 元素战技与霜林圣域 ----------------------------------------------------------------------

def test_press_skill_opens_sanctuary_and_shreds():
    r, result = step(request(), la.cast_skill())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    period, = result.periodic_effects
    assert period.effect_id == 'lauma.sanctuary' and period.duration == 15 and state(r).sanctuary
    shred, = [e for e in result.applied_effects if e.effect_id == 'lauma.shred']
    assert shred.duration == 10 and shred.buff.elemental_resistance_shred == {
        Element.DENDRO: pytest.approx(.25), Element.HYDRO: pytest.approx(.25)}
    assert state(r).a1_active


def test_sanctuary_tick_adds_mastery():
    r, _ = step(request(mastery=500), la.cast_skill())
    _, tick = step(r, la.cast_sanctuary_tick())
    damage = tick.damages[0]
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param4'))
    assert damage.breakdown.additive_base_damage == pytest.approx(param('combat2', 'param5') * 500)
    with pytest.raises(ValueError, match='Sanctuary'):
        step(expire_lauma(r, 'sanctuary'), la.cast_sanctuary_tick())


@pytest.mark.parametrize('dew', [1, 3])
def test_hold_skill_consumes_dew_into_moon_song(dew):
    r, result = step(request(mastery=400), la.cast_skill_hold(), inputs=LaumaInputs(dew=dew))
    first, bloom = result.damages
    assert first.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    assert isinstance(bloom, ReactionDamageResult) and bloom.breakdown.reaction == Reaction.LUNAR_BLOOM
    assert bloom.contributions[0].base_damage == pytest.approx(param('combat2', 'param3') * dew * 400)
    assert state(r).moon_song == dew
    with pytest.raises(ValueError, match='Verdant Dew'):
        step(request(), la.cast_skill_hold())


def test_a4_skill_bonus_from_mastery():
    r, _ = step(request(mastery=500), la.cast_skill())
    _, high = step(r, la.cast_skill())
    r2, _ = step(request(ascension=1, mastery=500), la.cast_skill())
    _, low = step(r2, la.cast_skill())
    # 500 精通 × 0.04% = 20% 元素战技增伤。
    assert (high.damages[0].breakdown.damage_bonus_multiplier
            - low.damages[0].breakdown.damage_bonus_multiplier) == pytest.approx(.2)
    r3, _ = step(request(mastery=1200), la.cast_skill())
    r4, _ = step(request(ascension=1, mastery=1200), la.cast_skill())
    assert (step(r3, la.cast_skill())[1].damages[0].breakdown.damage_bonus_multiplier
            - step(r4, la.cast_skill())[1].damages[0].breakdown.damage_bonus_multiplier) == pytest.approx(.32)


# ---- 爆发、月咏与苍色祷歌 ----------------------------------------------------------------------

def test_burst_grants_hymns_and_converts_moon_song_once():
    r, _ = step(request(), la.cast_skill_hold(), inputs=LaumaInputs(dew=2))
    r, burst = step(r, la.cast_burst())
    s = state(r)
    assert (s.hymn_burst, s.hymn_song, s.moon_song, s.song_converted) == (18, 12, 0, True)
    r, _ = step(r, la.cast_skill_hold(), inputs=LaumaInputs(dew=3))
    # 同一次爆发只转化一次；长按的直接月绽放本身消耗一层苍色祷歌（月咏来源）。
    assert state(r).moon_song == 3 and state(r).hymn_song == 11
    r2, _ = step(request(), la.cast_burst())
    r2, _ = step(r2, la.cast_skill_hold(), inputs=LaumaInputs(dew=1))
    # 爆发后 15 秒内获得月咏也转化（6 层），随后长按的直接月绽放消耗其中一层。
    assert (state(r2).hymn_song, state(r2).moon_song) == (5, 0)


def bloom_damage(r, reaction=Reaction.BLOOM, origin='indirect', source=XINGQIU):
    element = 'dendro'
    damage = ReactionDamageRequest(reaction=reaction, element=element, origin=origin,
                                   contributors=[ReactionContributor(source_id=source, base_damage=100)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return damage.contributors[0].modifiers


def test_pale_hymn_consumption_and_bonus():
    r, _ = step(request(mastery=500), la.cast_burst())
    mods = bloom_damage(r)
    assert mods[-1].additive_base_damage == pytest.approx(param('combat3', 'param3') * em(r))
    assert state(r).hymn_burst == 17
    lunar = bloom_damage(r, Reaction.LUNAR_BLOOM, 'direct')
    assert lunar[-1].additive_base_damage == pytest.approx(param('combat3', 'param4') * em(r))
    assert lunar[-1].base_damage_bonus == pytest.approx(min(.14, em(r) * .000175))
    assert state(r).hymn_burst == 16


def test_hymn_consumption_order():
    s = LaumaState(hymn_burst=2, hymn_song=1, hymn_c6=1)
    assert mechanics.consume_hymn(s) and s.hymn_c6 == 0
    assert mechanics.consume_hymn(s) and s.hymn_song == 0
    assert mechanics.consume_hymn(s) and s.hymn_burst == 1


# ---- 突破与命座 -------------------------------------------------------------------------------

def test_a1_nascent_fixed_crit_and_gleam_lunar_crit():
    r, _ = step(request(), la.cast_skill())
    nascent = bloom_damage(r, Reaction.HYPERBLOOM)
    assert nascent[-1].fixed_crit_rate == pytest.approx(.15) and nascent[-1].fixed_crit_damage == pytest.approx(1)
    assert not [m for m in bloom_damage(r, Reaction.LUNAR_BLOOM, 'direct') if m.crit_rate]
    g, _ = step(gleaming(), la.cast_skill())
    assert not [m for m in bloom_damage(g, Reaction.BLOOM) if m.fixed_crit_rate is not None]
    gleam = bloom_damage(g, Reaction.LUNAR_BLOOM, 'direct')
    assert gleam[-1].crit_rate == pytest.approx(.1) and gleam[-1].crit_damage == pytest.approx(.2)
    assert not [m for m in bloom_damage(expire_lauma(g, 'a1'), Reaction.LUNAR_BLOOM, 'direct') if m.crit_rate]


def test_c2_extra_hymn_scaling_and_gleam_bonus():
    r, _ = step(gleaming(2, mastery=500), la.cast_burst())
    lunar = bloom_damage(r, Reaction.LUNAR_BLOOM, 'direct')[-1]
    assert lunar.additive_base_damage == pytest.approx((param('combat3', 'param4') + 4) * em(r))
    assert lunar.damage_bonus == pytest.approx(.4)
    bloom = bloom_damage(r)[-1]
    assert bloom.additive_base_damage == pytest.approx((param('combat3', 'param3') + 5) * em(r))


def test_c4_energy_on_sanctuary_hit():
    r, _ = step(request(4), la.cast_skill())
    r, tick = step(r, la.cast_sanctuary_tick())
    assert [e.amount for e in tick.energy_events if e.kind == 'direct_energy'] == [4]
    _, again = step(r, la.cast_sanctuary_tick())
    assert not [e for e in again.energy_events if e.kind == 'direct_energy']


def test_c6_sanctuary_bloom_grants_hymns_without_consuming():
    r, _ = step(gleaming(6), la.cast_burst())
    r, _ = step(r, la.cast_skill())
    r, tick = step(r, la.cast_sanctuary_tick())
    followup, = tick.followups
    assert followup.skill.source.key == 'c6_sanctuary_bloom' and followup.skill.reaction_damage == Reaction.LUNAR_BLOOM
    before = state(r).hymns
    r = r.model_copy(deep=True, update={'action': followup.skill})
    result = calculate_action(r)
    r = apply_action_result(r, result)
    assert state(r).hymns == before + 2 and state(r).hymn_c6 == 2
    assert result.damages[0].breakdown.reaction == Reaction.LUNAR_BLOOM
    assert result.damages[0].contributions[0].modifiers['elevation'] == pytest.approx(.25)


def test_c6_normal_attack_consumes_hymn():
    r, _ = step(request(6), la.cast_burst())
    r, hit = step(r, la.cast_normal(1))
    assert isinstance(hit.damages[0], ReactionDamageResult)
    # 普攻转化时消耗一层，月绽放伤害本身再消耗一层。
    assert state(r).hymn_burst == 16
    _, plain = step(request(5), la.cast_normal(1))
    assert not isinstance(plain.damages[0], ReactionDamageResult)


def test_c1_heal_action():
    r, _ = step(request(1, mastery=400), la.cast_skill())
    r, heal = step(r, la.cast_c1_heal())
    assert heal.healings[0].healing.amount == pytest.approx(em(r) * 5)
    with pytest.raises(ValueError, match='Threads'):
        step(request(0), la.cast_c1_heal())


def test_state_validation_and_roundtrip():
    bad = request(0)
    bad.character_states[ID] = LaumaState(hymn_c6=2)
    with pytest.raises(ValueError, match='constellation 6'):
        calculate_action(bad)
    s = LaumaState(sanctuary=True, moon_song=2, burst_window=True, hymn_burst=5, hymn_song=6, a1_active=True)
    assert LaumaState.model_validate_json(s.model_dump_json()) == s and s.hymns == 11


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('lauma', 'xingqiu'), seed=1):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def frames(out, fragment):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and fragment in e.details['skill']]


def test_battle_sanctuary_cadence():
    out = battle(0, [act('skill'), Wait(frames=1000)])
    assert out.completed, out.error
    ticks = frames(out, '霜林圣域攻击伤害')
    assert ticks == [62 + 117 * i for i in range(8)]


def test_battle_hold_needs_dew_then_consumes_it():
    assert 'Verdant Dew' in battle(0, [act('skill_hold')]).error
    steps = [act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=400), Swap(actor='lauma'), Wait(frames=400),
             act('skill_hold'), Wait(frames=60)]
    out = battle(0, steps)
    assert out.completed, out.error
    consumed = [e for e in out.logs if e.kind == 'reaction_output' and e.details.get('kind') == 'verdant_dew'
                and e.details.get('operation') == 'consume']
    hold = [e for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill_hold']
    assert hold and (consumed or out.final_state['characters'][str(ID)]['moon_song'] >= 1)
    ticks = frames(out, '霜林圣域攻击伤害')
    assert hold[0].frame + 62 in ticks


def test_battle_c1_heals_on_lunar_bloom():
    steps = [act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=300)]
    out = battle(1, steps)
    assert out.completed, out.error
    heals = [e for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'c1_heal']
    blooms = [e for e in out.logs if e.kind == 'reaction' and e.details.get('reaction') == 'lunar_bloom']
    assert blooms and heals and heals[0].frame >= blooms[0].frame + 5
