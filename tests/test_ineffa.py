"""伊涅芙：固定数据、薇尔琪塔、护盾、月感电修正、参数重构、命座与按帧战斗。"""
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
from gi_simulator.models.events import ReactionEvent, ShieldEvent
from gi_simulator.models.reactions import (ReactionContributor, ReactionDamageRequest, ReactionDamageResult,
                                           ReactionDamageResolvedEvent)
from gi_simulator.skills import collect_character_buffs
from gi_simulator.engine.reactions import calculate_reaction_damage
from gi_simulator.skills.ineffa import actions as a
from gi_simulator.skills.ineffa import mechanics
from gi_simulator.skills.ineffa.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.ineffa.mechanics import expire_ineffa
from gi_simulator.skills.ineffa.models import IneffaState
from gi_simulator.skills.ineffa.validation import validate_data

ID = 10000116
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'ineffa'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['ineffa']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, attack=None):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=a.cast_skill(), party=[
        PartyMember(character=load_character('ineffa', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if attack is not None:
        r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    return r


def step(r, action, *, active=0, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active, 'hit': True,
                                        **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def raw_effects(r, action, *, active=0):
    """直接取角色规则的 ActionEffects（含护盾事件），不经过通用结算。"""
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active})
    mechanics.initialize_state(r)
    return mechanics.build_effects(r)


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('ineffa')
    assert registration.energy_max == 60 and registration.constellation_id == 11601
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
    assert skill.element == (Element.NONE if element == 'none' else Element.ELECTRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/ineffa.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('4秒', '6秒')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


def test_reaction_capabilities_enable_lunar_charged_and_moonsign():
    context, = mechanics.reaction_capabilities(request())
    assert context.enabled_variants == {Reaction.LUNAR_CHARGED} and context.moonsign_members == {ID}


# ---- 战技：护盾与薇尔琪塔 ----------------------------------------------------------------

@pytest.mark.parametrize('cons', [0, 1])
def test_skill_shield_birgitta_and_c1(cons):
    r, result = step(request(cons, attack=2000), a.cast_skill())
    s = state(r)
    absorption = param('combat2', 'param2') * 2000 + param('combat2', 'param3')
    assert s.shield_active and s.shield_absorption == pytest.approx(absorption)
    shield, = [e for e in raw_effects(request(cons, attack=2000), a.cast_skill()).emitted_events
               if isinstance(e, ShieldEvent)]
    assert shield.absorption == pytest.approx(absorption) and shield.duration == 20
    period, = result.periodic_effects
    assert period.effect_id.startswith('ineffa.birgitta_') and period.duration == pytest.approx(20 + 68 / 60)
    assert period.action.key == 'birgitta_tick' and period.action.level_mode == 'final'
    assert s.birgitta_active and s.c1_active == (cons >= 1)
    assert ('ineffa.c1', 20) in {(e.key, e.duration) for e in result.state_events} or cons < 1


def test_birgitta_discharge_and_a1_extra_strike():
    r, _ = step(request(), a.cast_skill())
    _, plain = step(r, a.cast_birgitta_discharge())
    assert len(plain.damages) == 1 and not plain.followups
    assert plain.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param4'))
    cloudy = r.model_copy(deep=True)
    state(cloudy).thundercloud = True
    _, extra = step(cloudy, a.cast_birgitta_discharge())
    followup, = extra.followups
    assert followup.skill.reaction_damage == Reaction.LUNAR_CHARGED and followup.skill.multiplier == pytest.approx(.65)
    low, _ = step(request(ascension=0), a.cast_skill())
    state(low).thundercloud = True
    assert not step(low, a.cast_birgitta_discharge())[1].followups
    with pytest.raises(ValueError, match='Birgitta'):
        step(expire_ineffa(r, 'birgitta'), a.cast_birgitta_discharge())


def test_direct_lunar_strike_uses_lunar_charged_formula():
    r, _ = step(request(attack=2000), a.cast_skill())
    # 直接月感电：攻击力 × 65% × 3 × (1 + 月兆祝赐 14%) × 精通区 × 抗性（10%）；不计普通增伤与防御。
    em = resolve_member_stats(r, 0)['elemental_mastery']
    direct = ReactionDamageRequest(reaction=Reaction.LUNAR_CHARGED, element='electro', origin='direct',
                                   contributors=[ReactionContributor(source_id=ID, base_damage=2000 * .65,
                                                                     mastery=em)])
    mechanics.prepare_reaction_damage(r, direct, ActionEffects())
    expected = 2000 * .65 * 3 * 1.14 * (1 + 6 * em / (2000 + em)) * .9
    assert calculate_reaction_damage(direct).non_critical == pytest.approx(expected)


# ---- 元素爆发：参数重构与二命 ---------------------------------------------------------------

def test_burst_a4_mastery_goes_to_ineffa_and_active_member():
    r, result = step(request(attack=2000), a.cast_burst())
    assert state(r).a4_mastery == pytest.approx(120)
    assert ('ineffa.a4', 20) in {(e.key, e.duration) for e in result.state_events}
    names = lambda req, i: {b.name: b for b in collect_character_buffs(req, i)}
    assert names(r, 0)['参数重构'].elemental_mastery == pytest.approx(120)
    assert '参数重构' not in names(r, 1)
    on_field = r.model_copy(update={'active_index': 1})
    assert names(on_field, 1)['参数重构'].elemental_mastery == pytest.approx(120)
    assert '参数重构' not in names(expire_ineffa(r, 'a4'), 0)
    low, _ = step(request(ascension=1), a.cast_burst())
    assert state(low).a4_mastery == 0


def test_burst_resummons_birgitta():
    r, _ = step(request(), a.cast_skill())
    _, burst = step(r, a.cast_burst())
    period, = burst.periodic_effects
    assert period.effect_id.startswith('ineffa.birgitta_') and period.duration == pytest.approx(20 + 111 / 60)
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))


@pytest.mark.parametrize('cons', [1, 2])
def test_c2_edict_and_burst_shield(cons):
    _, burst = step(request(cons), a.cast_burst(), active=1)
    shields = [e for e in raw_effects(request(cons), a.cast_burst(), active=1).emitted_events
               if isinstance(e, ShieldEvent)]
    keys = [f.skill.source.key for f in burst.followups]
    if cons < 2:
        assert not shields and not keys
        return
    assert keys == ['c2_edict'] and burst.followups[0].skill.multiplier == pytest.approx(3)
    assert shields[0].target_id == XINGQIU


# ---- 月感电修正与命座 ------------------------------------------------------------------------

def modifiers(r, reaction=Reaction.LUNAR_CHARGED, element='electro'):
    damage = ReactionDamageRequest(reaction=reaction, element=element, origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=XINGQIU)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: c.modifiers[-1] for c in damage.contributors if c.modifiers}


@pytest.mark.parametrize('cons,attack,base,bonus', [(0, 1000, .07, 0), (0, 3000, .14, 0), (1, 1000, .07, .25),
                                                     (1, 3000, .14, .5)])
def test_lunar_modifiers(cons, attack, base, bonus):
    r, _ = step(request(cons, attack=attack), a.cast_skill())
    mods = modifiers(r)
    for source in (ID, XINGQIU):
        assert mods[source].base_damage_bonus == pytest.approx(base)
        assert mods[source].damage_bonus == pytest.approx(bonus)
    assert not modifiers(r, Reaction.STELLAR_SWIRL, 'cryo')


def lunar_event():
    return ReactionEvent(source_id=XINGQIU, reaction=Reaction.LUNAR_CHARGED, elements=['hydro', 'electro'])


def test_c4_energy_with_interval():
    r, _ = step(request(4), a.cast_skill())
    effects = ActionEffects()
    mechanics.on_event(r, lunar_event(), effects)
    assert [e.amount for e in effects.energy_events] == [5]
    assert ('ineffa.c4_icd', 4) in {(e.key, e.duration) for e in effects.state_events}
    again = ActionEffects()
    mechanics.on_event(r, lunar_event(), again)
    assert not again.energy_events
    ready = expire_ineffa(r, 'c4_icd')
    later = ActionEffects()
    mechanics.on_event(ready, lunar_event(), later)
    assert later.energy_events
    r3, _ = step(request(3), a.cast_skill())
    none = ActionEffects()
    mechanics.on_event(r3, lunar_event(), none)
    assert not none.energy_events


def cloud_damage_event(origin='indirect'):
    damage = ReactionDamageRequest(reaction=Reaction.LUNAR_CHARGED, element='electro', origin=origin,
                                   contributors=[ReactionContributor(source_id=XINGQIU, base_damage=100)])
    return ReactionDamageResolvedEvent(source_id=XINGQIU, result=calculate_reaction_damage(damage))


def test_c6_strike_requires_c1_window_and_interval():
    r, _ = step(request(6), a.cast_skill())
    effects = ActionEffects()
    mechanics.on_reaction_damage(r, cloud_damage_event(), effects)
    assert [f.skill.source.key for f in effects.followups] == ['c6_strike']
    assert effects.followups[0].skill.multiplier == pytest.approx(1.35)
    again = ActionEffects()
    mechanics.on_reaction_damage(r, cloud_damage_event(), again)
    assert not again.followups
    direct = ActionEffects()
    mechanics.on_reaction_damage(expire_ineffa(r, 'c6_icd'), cloud_damage_event('direct'), direct)
    assert not direct.followups
    closed = ActionEffects()
    mechanics.on_reaction_damage(expire_ineffa(expire_ineffa(r, 'c6_icd'), 'c1'), cloud_damage_event(), closed)
    assert not closed.followups


def test_state_validation_and_roundtrip():
    bad = request(0)
    bad.character_states[ID] = IneffaState(c1_active=True)
    with pytest.raises(ValueError, match='constellation 1'):
        calculate_action(bad)
    s = IneffaState(birgitta_active=True, thundercloud=True, a4_mastery=150.5, c1_active=True, c4_ready=False)
    assert IneffaState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('ineffa', 'xingqiu'), seed=1):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def frames(out, fragment):
    return [e.frame for e in out.logs if e.kind == 'damage' and fragment in e.details['skill']]


def test_battle_birgitta_cadence_and_expiry():
    out = battle(0, [act('skill'), Wait(frames=1400)])
    assert out.completed, out.error
    ticks = frames(out, '薇尔琪塔放电伤害')
    assert ticks[:3] == [110, 229, 348] and len(ticks) == 10 and ticks[-1] < 68 + 1200


def test_battle_burst_replaces_birgitta():
    out = battle(0, [act('skill'), Wait(frames=300), act('burst'), Wait(frames=400)])
    assert out.completed, out.error
    ticks = frames(out, '薇尔琪塔放电伤害')
    burst_start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    after = [t for t in ticks if t > burst_start]
    assert after[0] == burst_start + 111 + 42 and after[1] - after[0] == 119


def test_battle_lunar_charged_and_a1_strike():
    steps = [act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=600)]
    out = battle(0, steps)
    assert out.completed, out.error
    lunar = [e for e in out.logs if e.kind == 'damage' and e.details.get('reaction') == 'lunar_charged']
    assert lunar, 'electro + hydro should produce Lunar-Charged with Ineffa in the party'
    assert frames(out, '薇尔琪塔·额外放电')
    ticks = frames(out, '薇尔琪塔放电伤害')
    assert all(any(f - t == 38 for t in ticks) for f in frames(out, '薇尔琪塔·额外放电'))
    assert not [e for e in out.logs if e.kind == 'damage' and e.details.get('reaction') == 'electro_charged']


def test_battle_is_deterministic_per_seed():
    steps = [act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=600)]
    one, two = battle(0, steps, seed=7), battle(0, steps, seed=7)
    assert one.total_damage == pytest.approx(two.total_damage)


def test_battle_pending_skill_birgitta_survives_immediate_burst():
    # gcsim：爆发移除已召唤的薇尔琪塔；战技的薇尔琪塔若尚未召唤，仍会出现并放电，直到爆发召唤的替换它。
    out = battle(0, [act('skill'), act('burst'), Wait(frames=400)])
    assert out.completed, out.error
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    ticks = frames(out, '薇尔琪塔放电伤害')
    assert ticks[0] == 110 and ticks[1] == burst + 111 + 42


def test_battle_skill_recast_keeps_old_birgitta_until_new_summon():
    out = battle(0, [act('skill'), Wait(frames=968), act('skill'), Wait(frames=200)])
    assert out.completed, out.error
    second = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill'][1]
    ticks = frames(out, '薇尔琪塔放电伤害')
    old = [t for t in ticks if second <= t < second + 68]
    # 旧薇尔琪塔在新的召唤（第 68 帧）之前仍按原节奏放电。
    assert second == 1000 and old == [110 + 119 * 8] and second + 110 in ticks
