"""哥伦比娅：固定数据、引力涟漪、引力值与引力干涉、月露涤荡、月之领域、月曜修正、命座与按帧战斗。"""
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
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest, ReactionDamageResult
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.columbina import actions as co
from gi_simulator.skills.columbina import mechanics
from gi_simulator.skills.columbina.definition import DEFINITION, MECHANISMS, elevation
from gi_simulator.skills.columbina.mechanics import expire_columbina
from gi_simulator.skills.columbina.models import ColumbinaState
from gi_simulator.skills.columbina.validation import validate_data

ID = 10000125
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'columbina'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['columbina']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, party=('xingqiu',), hp=None):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=co.cast_skill(), party=[
        PartyMember(character=load_character('columbina', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    if hp is not None:
        r.party[0].buffs.append(Buff(name='test HP', flat_hp=hp - resolve_member_stats(r, 0)['hp']))
    return r


def gleaming(cons=0, **kwargs):
    return request(cons, party=('ineffa', 'xingqiu'), **kwargs)


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def hp(r):
    return resolve_member_stats(r, 0)['hp']


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('columbina')
    assert registration.energy_max == 60 and registration.constellation_id == 12501
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = co.damage(key, level=level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type and skill.element == Element[element.upper()]


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/columbina.json'
    data = json.loads(path.read_text())
    data['c2']['description'] = data['c2']['description'].replace('34%', '40%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c2'):
        validate_data(tmp_path)


def test_capabilities_enable_all_lunar_reactions():
    context, = mechanics.reaction_capabilities(request())
    assert context.enabled_variants == {Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE}
    assert context.moonsign_members == {ID}


def test_constellation_elevation_is_cumulative():
    assert [elevation(c) for c in range(7)] == [0, 1.5, 8.5, 10, 11.5, 13, 20]


# ---- 战技、引力值与引力干涉 --------------------------------------------------------------------

def test_skill_summons_ripple_and_resets_gravity():
    r = request(hp=40000)
    r.character_states[ID] = ColumbinaState(gravity_lb=30)
    r, result = step(r, co.cast_skill())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    period, = result.periodic_effects
    assert period.effect_id == 'columbina.ripple' and period.duration == pytest.approx(25 + 21 / 60)
    assert state(r).ripple and state(r).gravity == 0
    _, tick = step(r, co.cast_ripple_tick())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))


def test_gravity_signals_and_dominant_type():
    s = ColumbinaState()
    mechanics.gain_gravity(s, 'lc')
    assert not s.gravity_signal  # 涟漪不存在
    s.ripple = True
    mechanics.gain_gravity(s, 'lb')
    assert s.gravity_signal and s.gravity_last == 'lb'
    s.gravity_lb, s.gravity_lcr = 10, 20
    assert mechanics.dominant_type(request(), s) == 'lcr'
    # 全为零：按队伍雷 / 草 / 岩人数（伊涅芙为雷）。
    assert mechanics.dominant_type(gleaming(), ColumbinaState()) == 'lc'


@pytest.mark.parametrize('kind,hits,reaction', [('lc', 1, Reaction.LUNAR_CHARGED), ('lb', 5, Reaction.LUNAR_BLOOM),
                                                ('lcr', 1, Reaction.LUNAR_CRYSTALLIZE)])
def test_interference_damage_by_type(kind, hits, reaction):
    r, _ = step(request(hp=40000), co.cast_skill())
    r, result = step(r, co.cast_interference(kind))
    assert len(result.damages) == hits and all(isinstance(d, ReactionDamageResult) for d in result.damages)
    assert all(d.breakdown.reaction == reaction for d in result.damages)
    assert state(r).a1_stacks == 1
    r, _ = step(r, co.cast_interference(kind))
    r, _ = step(r, co.cast_interference(kind))
    r, _ = step(r, co.cast_interference(kind))
    assert state(r).a1_stacks == 3
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert names['月诱'].crit_rate == pytest.approx(.15)


def test_moondew_cleanse():
    _, result = step(request(hp=40000), co.cast_moondew())
    assert len(result.damages) == 3 and all(d.breakdown.reaction == Reaction.LUNAR_BLOOM for d in result.damages)


# ---- 修正与命座 --------------------------------------------------------------------------------

def lunar_mods(r, reaction=Reaction.LUNAR_CHARGED, element='electro'):
    damage = ReactionDamageRequest(reaction=reaction, element=element, origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=XINGQIU)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: c.modifiers[-1] for c in damage.contributors if c.modifiers}


@pytest.mark.parametrize('cons', [0, 2, 6])
def test_lunar_base_domain_and_elevation(cons):
    r, _ = step(request(cons, hp=30000), co.cast_burst())
    mods = lunar_mods(r)
    base = min(.07, hp(r) / 1000 * .002)
    for source in (ID, XINGQIU):
        assert mods[source].base_damage_bonus == pytest.approx(base)
        assert mods[source].damage_bonus == pytest.approx(param('combat3', 'param2', 13 if cons >= 5 else 10))
        assert mods[source].elevation == pytest.approx(elevation(cons) / 100)
    plain = lunar_mods(expire_columbina(r, 'domain'))
    assert plain[ID].damage_bonus == 0
    assert not lunar_mods(r, Reaction.STELLAR_SWIRL, 'cryo')


def test_c1_instant_interference_and_gleam_energy():
    r, result = step(request(1), co.cast_skill())
    assert state(r).c1_pending and not state(r).c1_ready
    r2, _ = step(r, co.cast_skill())
    r3, _ = step(gleaming(1), co.cast_skill())
    _, gleam = step(r3, co.cast_interference('lc'))
    assert [e.amount for e in gleam.energy_events if e.kind == 'direct_energy'] == [6]


def test_c2_hp_and_gleam_attack():
    r, _ = step(gleaming(2, hp=30000), co.cast_skill())
    before = hp(r)
    r, _ = step(r, co.cast_interference('lc'))
    assert state(r).c2_type == 'lc'
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert names['皎辉'].hp_percent == pytest.approx(.4)
    assert names['皎辉·满辉'].flat_attack == pytest.approx(state(r).c2_hp * .01)
    assert state(r).c2_hp == pytest.approx(before)
    assert '皎辉' not in {b.name for b in collect_character_buffs(expire_columbina(r, 'c2'), 0)}


def test_c4_energy_and_flat_damage_once_per_15s():
    r, _ = step(request(4, hp=40000), co.cast_skill())
    r, first = step(r, co.cast_interference('lb'))
    assert [e.amount for e in first.energy_events if e.kind == 'direct_energy' and e.target_id == ID] == [4]
    flat = 40000 * .025  # 触发时的生命值上限（随后二命皎辉才提升生命值）
    assert all(d.contributions[0].modifiers['additive_base_damage'] == pytest.approx(flat) for d in first.damages)
    _, second = step(r, co.cast_interference('lb'))
    assert all('additive_base_damage' not in d.contributions[0].modifiers or
               d.contributions[0].modifiers['additive_base_damage'] == 0 for d in second.damages)


def test_c6_crit_damage_in_domain():
    r, _ = step(request(6), co.cast_burst())
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=XINGQIU, reaction=Reaction.LUNAR_BLOOM, elements=['hydro', 'dendro']),
                       effects)
    assert state(r).c6_types == {'lb'}
    buff = {b.name: b for b in collect_character_buffs(r, 1)}['夜昏且暗，且随月光']
    assert buff.elemental_crit_damage == {Element.DENDRO: pytest.approx(.8), Element.HYDRO: pytest.approx(.8)}
    assert not state(expire_columbina(r, 'c6_lb')).c6_types


def test_state_validation_and_roundtrip():
    bad = request(0)
    bad.character_states[ID] = ColumbinaState(c2_type='lc')
    with pytest.raises(ValueError, match='constellation 2'):
        calculate_action(bad)
    s = ColumbinaState(ripple=True, gravity_lc=12.5, gravity_last='lc', domain=True, a1_stacks=2, c6_types={'lb'})
    assert ColumbinaState.model_validate_json(s.model_dump_json()) == s and s.gravity == 12.5


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('columbina', 'ineffa', 'xingqiu'), seed=1):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def frames(out, fragment):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and fragment in e.details['skill']]


def test_battle_ripple_cadence():
    out = battle(0, [act('skill'), Wait(frames=1600)], party=('columbina', 'xingqiu'))
    assert out.completed, out.error
    ticks = frames(out, '引力涟漪')
    assert ticks[:2] == [138, 255] and all(t < 21 + 1500 for t in ticks)


def test_battle_gravity_fills_from_lunar_charged():
    steps = [act('skill'), Swap(actor='ineffa'), act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=900)]
    out = battle(0, steps)
    assert out.completed, out.error
    triggers = [e for e in out.logs if e.kind == 'gravity_interference']
    assert triggers and triggers[0].details['reaction'] == 'lc'
    assert frames(out, '引力干涉·月感电')[0] == triggers[0].frame + 43


def test_battle_c1_triggers_on_skill():
    out = battle(1, [act('skill'), Wait(frames=100)])
    assert out.completed, out.error
    assert frames(out, '引力干涉')[0] == 21 + 43


def test_a4_extra_hit_chance_only_in_domain():
    r = request()
    assert mechanics.reaction_extra_hit(r, Reaction.LUNAR_CHARGED) == 0
    r, _ = step(r, co.cast_burst())
    assert mechanics.reaction_extra_hit(r, Reaction.LUNAR_CHARGED) == pytest.approx(.33)
    assert mechanics.reaction_extra_hit(r, Reaction.LUNAR_CRYSTALLIZE) == pytest.approx(.33)
    assert mechanics.reaction_extra_hit(r, Reaction.LUNAR_BLOOM) == 0
    low, _ = step(request(ascension=1), co.cast_burst())
    assert mechanics.reaction_extra_hit(low, Reaction.LUNAR_CHARGED) == 0


def test_battle_a4_extra_thundercloud_strikes():
    steps = [act('burst'), Swap(actor='ineffa'), act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=900)]
    strikes = []
    for seed in range(8):
        out = battle(0, steps, seed=seed)
        assert out.completed, out.error
        strikes.append(len([e for e in out.logs if e.kind == 'reaction_construct'
                            and e.details.get('operation') == 'extra_hit']))
    # 33% 概率：不同种子下次数不同，且确有额外雷击。
    assert sum(strikes) > 0 and len(set(strikes)) > 1


def test_battle_a4_moonridge_dew_in_domain():
    steps = [act('burst'), Swap(actor='lauma'), act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=400)]
    out = battle(0, steps, party=('columbina', 'lauma', 'xingqiu'))
    assert out.completed, out.error
    gained = [e for e in out.logs if e.kind == 'reaction_output' and e.details.get('output_kind') == 'moonridge_dew']
    assert [e.details['amount'] for e in gained] == [1, 2, 3]  # 18 秒内至多 3 枚
