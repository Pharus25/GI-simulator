"""纳西妲：固定数据、蕴种印与灭净三业、摩耶之殿、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.nahida import actions as na
from gi_simulator.skills.nahida import mechanics
from gi_simulator.skills.nahida.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.nahida.mechanics import expire_nahida
from gi_simulator.skills.nahida.models import NahidaState
from gi_simulator.skills.nahida.validation import validate_data

ID = 10000073
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'nahida'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['nahida']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, party=('xingqiu',), mastery=None):
    level = {6: 90, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=na.cast_skill(), party=[
        PartyMember(character=load_character('nahida', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    if mastery is not None:
        r.party[0].buffs.append(Buff(name='test EM', elemental_mastery=mastery - resolve_member_stats(r, 0)['elemental_mastery']))
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def reaction(r, kind=Reaction.QUICKEN, elements=('electro', 'dendro')):
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=XINGQIU, reaction=kind, elements=list(elements)), effects)
    return effects


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('nahida')
    assert registration.energy_max == 50 and registration.constellation_id == 7301
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert na.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/nahida.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('250点', '300点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_skill_seeds_and_reaction_triggers_karma_with_interval():
    assert not reaction(request()).followups  # 无蕴种印
    r, result = step(request(), na.cast_skill())
    assert state(r).seed
    first = reaction(r)
    assert [f.skill.source.key for f in first.followups] == ['tri_karma']
    icd, = [e for e in first.state_events if e.key == 'nahida.karma_icd']
    assert icd.duration == pytest.approx(param('combat2', 'param5'))
    assert not reaction(r).followups and not state(r).karma_ready
    assert state(expire_nahida(r, 'karma_icd')).karma_ready


@pytest.mark.parametrize('ongoing', [False, True])
def test_ongoing_burning_does_not_trigger_karma(ongoing):
    """gcsim 只在燃烧开始时发出 OnBurning：燃烧进行中的再次附着不触发灭净三业。"""
    r, _ = step(request(), na.cast_skill())
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=XINGQIU, reaction=Reaction.BURNING, elements=['pyro', 'dendro'],
                                        ongoing=ongoing), effects)
    assert bool(effects.followups) is not ongoing


def test_bloom_damage_triggers_karma():
    r, _ = step(request(), na.cast_skill())
    damage = ReactionDamageRequest(reaction=Reaction.BLOOM, element='dendro', contributors=[
        ReactionContributor(source_id=XINGQIU, base_damage=1)])
    from gi_simulator.engine.reactions import calculate_reaction_damage
    from gi_simulator.models.reactions import ReactionDamageResolvedEvent
    effects = ActionEffects()
    mechanics.on_reaction_damage(r, ReactionDamageResolvedEvent(source_id=XINGQIU,
                                 result=calculate_reaction_damage(damage)), effects)
    assert effects.followups


@pytest.mark.parametrize('mastery,bonus,crit', [(200, 0, 0), (500, .3, .09), (1200, .8, .24)])
def test_karma_damage_and_a4(mastery, bonus, crit):
    r, _ = step(request(mastery=mastery), na.cast_skill())
    r = r.model_copy(deep=True, update={'action': DEFINITION.damage('tri_karma', 10, 'final'), 'cast_type': None})
    result = calculate_action(r)
    breakdown = result.damages[0].breakdown
    assert breakdown.additive_base_damage == pytest.approx(param('combat2', 'param4') * mastery)
    base = calculate_action(r.model_copy(update={'action': DEFINITION.damage('skill_press', 10, 'final')})).damages[0]
    assert breakdown.damage_bonus_multiplier - base.breakdown.damage_bonus_multiplier == pytest.approx(bonus)


def test_shrine_counts_and_a1():
    r, _ = step(request(party=('xingqiu', 'xiangling', 'raidenshogun'), mastery=800), na.cast_burst())
    s = state(r)
    assert (s.pyro, s.electro, s.hydro) == (1, 1, 1) and s.shrine
    assert s.a1_mastery == pytest.approx(200)
    assert mechanics.karma_interval(s) == pytest.approx(param('combat2', 'param5') - param('combat3', 'param3'))
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert names['净善摄受明论'].elemental_mastery == pytest.approx(200)
    assert names['净善摄受明论'].extra  # gcsim Extra：不计入赤沙之杖等面板换算（KQM 实测）
    c1, _ = step(request(1, party=('xingqiu',)), na.cast_burst())
    assert (state(c1).pyro, state(c1).electro, state(c1).hydro) == (1, 1, 2)


def test_c2_reaction_crit_and_defense():
    r, _ = step(request(2), na.cast_skill())
    effects = reaction(r)
    assert [e.effect_id for e in effects.applied_effects] == ['nahida.c2_defense']
    damage = ReactionDamageRequest(reaction=Reaction.HYPERBLOOM, element='dendro', contributors=[
        ReactionContributor(source_id=XINGQIU)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    modifier = damage.contributors[0].modifiers[-1]
    assert modifier.fixed_crit_rate == pytest.approx(.2) and modifier.fixed_crit_damage == pytest.approx(1)


def test_c4_and_c6():
    r, _ = step(request(6), na.cast_skill())
    assert '比量现行之茎' in {b.name for b in collect_character_buffs(r, 0)}
    r, _ = step(r, na.cast_burst())
    r, hit = step(r, na.cast_normal(1))
    assert [f.skill.source.key for f in hit.followups] == ['c6_karma']
    _, again = step(r, na.cast_normal(2))
    assert not again.followups


def test_state_roundtrip():
    s = NahidaState(seed=True, shrine=True, pyro=1, electro=2, a1_mastery=120.5, c6_count=3)
    assert NahidaState.model_validate_json(s.model_dump_json()) == s


def test_battle_karma_from_electro_reactions():
    r = BattleRequest(party=[PartyMember(character=load_character(k)) for k in ('nahida', 'raidenshogun')],
                      rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='raidenshogun'),
                                                 ActionCommand(action='skill'), Wait(frames=600)])], log_mode='full')
    out = simulate_battle(r)
    assert out.completed, out.error
    karma = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and '灭净三业' in e.details['skill']]
    assert karma and all(b - a >= 150 for a, b in zip(karma, karma[1:]))
    assert [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]


@pytest.mark.parametrize('wait, triggers', [(54, 1), (55, 2)])
def test_battle_karma_interval_lasts_through_its_expiry_frame(wait, triggers):
    """2.5 秒间隔在到期当帧（第 150 帧）仍算冷却中，第 151 帧的反应才再次触发（gcsim）。"""
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(k)) for k in ('nahida', 'fischl')], log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), Swap(actor='fischl'), ActionCommand(action='charged_attack'),
            Wait(frames=wait), ActionCommand(action='charged_attack'), Wait(frames=200)])]))
    assert out.completed, out.error
    electro = [e.frame for e in out.logs if e.kind == 'reaction' and e.actor != ID]
    assert electro[1] - electro[0] == 96 + wait
    karma = [e for e in out.logs if e.kind == 'damage' and e.actor == ID and '灭净三业' in e.details['skill']]
    assert len(karma) == triggers


@pytest.mark.parametrize('kind, element', [(Reaction.HYPERBLOOM, 'electro'), (Reaction.BURGEON, 'pyro')])
def test_core_reaction_event_does_not_trigger_karma(kind, element):
    """超绽放 / 烈绽放的反应对象是草原核，只在伤害命中敌人时触发灭净三业。"""
    r, _ = step(request(), na.cast_skill())
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=XINGQIU, reaction=kind,
                                        elements=['hydro', 'dendro', element]), effects)
    assert not effects.followups


def test_battle_skill_own_reaction_precedes_seed():
    """战技先结算反应再施加蕴种印：自身触发的原激化不触发灭净三业，之后的反应才触发（gcsim）。"""
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(k)) for k in ('fischl', 'nahida')], log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'), Swap(actor='nahida'), ActionCommand(action='skill'),
            Wait(frames=60), Swap(actor='fischl'), ActionCommand(action='charged_attack'), Wait(frames=60)])]))
    assert out.completed, out.error
    first, *later = [e.frame for e in out.logs if e.kind == 'reaction']
    cast, = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and '所闻遍计 · 点按' in e.details['skill']]
    karma = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and '灭净三业' in e.details['skill']]
    assert first == cast
    assert karma and karma[0] == later[0] + 3 > cast + 3
