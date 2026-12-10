"""薇斯纳：固定数据、巡风列装与剑气、翔风剑境界、整肃、灵剑星扩散、突破天赋、命座与按帧战斗。"""
import json
import shutil
from collections import Counter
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
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.vesna import actions as v
from gi_simulator.skills.vesna import mechanics
from gi_simulator.skills.vesna.definition import DEFINITION, MECHANISMS, PINIONS
from gi_simulator.skills.vesna.mechanics import expire_vesna
from gi_simulator.skills.vesna.models import VesnaState
from gi_simulator.skills.vesna.validation import validate_data

ID = 10000143
SHENHE = 10000063
FIXTURES = Path(__file__).with_name('fixtures') / 'vesna'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['vesna']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, attack=None, partner='shenhe'):
    level = {6: 90, 4: 70, 3: 60, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=v.cast_skill(), party=[
        PartyMember(character=load_character('vesna', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character(partner))])
    if attack is not None:
        r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def run(r, *actions):
    result = None
    for action in actions:
        r, result = step(r, action)
    return r, result


def state(r):
    return r.character_states[ID]


def multipliers(result):
    return [d.breakdown.skill_multiplier for d in result.damages if not isinstance(d, ReactionDamageResult)]


def mode(**extra):
    return VesnaState(mode=True, **extra)


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('vesna')
    assert registration.energy_max == 60 and registration.constellation_id == 14301
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = v.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.ANEMO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/vesna.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('150%', '160%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


# ---- 巡风列装与剑气 -------------------------------------------------------------------------

def test_skill_enters_mode_with_two_essence():
    r, result = step(request(), v.cast_skill())
    assert multipliers(result) == [pytest.approx(param('combat2', 'param1'))]
    assert state(r).mode and state(r).essence == 2 and state(r).level == 1


@pytest.mark.parametrize('n', range(1, 7))
def test_normal_attacks_in_mode_become_anemo_and_summon_pinions(n):
    plain = mechanics.build_effects(request(state=VesnaState()).model_copy(update={'action': v.cast_normal_attack(n)}))
    assert {d.element for d in plain.damages} == {Element.NONE}
    converted = mechanics.build_effects(request(state=mode()).model_copy(update={'action': v.cast_normal_attack(n)}))
    assert {d.element for d in converted.damages} == {Element.ANEMO}
    r, result = step(request(state=mode()), v.cast_normal_attack(n))
    hits = 2 if n == 3 else 1
    assert multipliers(result) == ([pytest.approx(param('combat1', f'param{n}'))] * hits
                                   + [pytest.approx(param('combat2', 'param10'))] * PINIONS[f'normal_attack_{n}'])
    assert state(r).essence_progress == PINIONS[f'normal_attack_{n}']


def test_pinions_restore_essence_up_to_three():
    r, _ = run(request(state=mode()), *[v.cast_charged_attack()] * 3)
    assert state(r).essence == 1
    r, _ = run(request(state=mode(essence_progress=17)), v.cast_charged_attack())
    assert state(r).essence == 3
    r, result = step(request(state=mode()), v.cast_plunge_collision())
    assert len(result.damages) == 1 and state(r).essence == 0


def test_burst_grants_essence():
    r, result = step(request(), v.cast_burst())
    assert multipliers(result) == [pytest.approx(param('combat3', 'param1'))]
    assert state(r).essence == 1


# ---- 翔风剑 ---------------------------------------------------------------------------------

def test_windborne_levels_and_cost():
    r, _ = step(request(ascension=0), v.cast_skill())
    r, lv1 = step(r, v.cast_skill())
    assert multipliers(lv1) == [pytest.approx(param('combat2', 'param2'))] and state(r).essence == 1
    r, lv2 = step(r, v.cast_windborne())
    assert multipliers(lv2) == [pytest.approx(param('combat2', 'param3')), pytest.approx(param('combat2', 'param4'))]
    assert state(r).essence == 0 and state(r).level == 3
    with pytest.raises(ValueError, match='Sword Essence'):
        step(r, v.cast_windborne())
    r = r.model_copy(deep=True)
    state(r).essence_progress = 6
    r, lv3 = step(r, v.cast_windborne())
    assert multipliers(lv3) == [pytest.approx(param('combat2', 'param6'))] * 4 + [pytest.approx(param('combat2', 'param8'))]
    assert state(r).max_level_casts == 1 and state(r).mode


@pytest.mark.parametrize('cons,casts', [(0, 3), (1, 4)])
def test_mode_ends_after_max_level_casts(cons, casts):
    r = request(cons, state=mode(level=3, essence_progress=18, free_max_level=cons >= 1))
    for i in range(casts):
        assert state(r).mode
        r, _ = step(r, v.cast_windborne())
    assert not state(r).mode and state(r).essence == 0 and state(r).level == 1
    if cons >= 1:
        # 一命：首次最高境界不消耗剑气，三层剑气可施放四次。
        assert casts == 4
    with pytest.raises(ValueError, match='Wind Patrol'):
        step(r, v.cast_windborne())


def test_c1_first_max_level_cast_is_free():
    r, _ = step(request(1), v.cast_skill())
    assert state(r).free_max_level
    r = r.model_copy(deep=True)
    state(r).level = 3
    r, _ = step(r, v.cast_skill())
    assert state(r).essence == 2 and not state(r).free_max_level
    r, _ = step(r, v.cast_skill())
    assert state(r).essence == 1


def test_mode_expiry_clears_essence():
    r, _ = step(request(), v.cast_skill())
    expired = expire_vesna(r, 'mode')
    assert not state(expired).mode and state(expired).essence == 0
    with pytest.raises(ValueError):
        expire_vesna(r, 'unknown')


# ---- 整肃 -----------------------------------------------------------------------------------

def blade(result):
    return result.damages[-1].non_critical


def test_a1_discipline_boosts_blades():
    r, _ = step(request(state=mode(level=2, essence_progress=18)), v.cast_windborne())
    assert state(r).discipline == [1]
    _, base = step(request(state=mode(level=2, essence_progress=18)), v.cast_windborne())
    stacked = request(state=mode(level=2, essence_progress=18, discipline=[1, 2, 3], next_layer=4))
    _, boosted = step(stacked, v.cast_windborne())
    # 本次施放获得的一层也计入：一层对四层。
    assert boosted.damages[1].non_critical == pytest.approx(base.damages[1].non_critical * 1.4 / 1.1)
    assert boosted.damages[0].non_critical == pytest.approx(base.damages[0].non_critical)
    assert not state(step(request(ascension=0, state=mode(essence_progress=6)), v.cast_windborne())[0]).discipline


def test_discipline_layers_expire_independently_and_cap():
    r = request(state=VesnaState(discipline=[1, 2, 3, 4, 5, 6], next_layer=7))
    r, _ = step(r, v.cast_burst())
    assert state(r).discipline == [2, 3, 4, 5, 6, 7]
    assert state(expire_vesna(r, 'discipline.4')).discipline == [2, 3, 5, 6, 7]
    assert state(expire_vesna(r, 'discipline.1')).discipline == [2, 3, 4, 5, 6, 7]
    r, _ = step(r, v.cast_skill())
    assert not state(r).discipline
    left = r.model_copy(deep=True)
    state(left).discipline = [7]
    mechanics.leave_field(left)
    assert not state(left).discipline


def test_c2_max_discipline_and_attack():
    r, _ = step(request(2), v.cast_skill())
    assert len(state(r).discipline) == 6
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert names['仪典·春之行列·满层攻击力'].attack_percent == pytest.approx(.4)
    assert not step(request(2, ascension=0), v.cast_skill())[0].character_states[ID].discipline
    assert not step(request(1), v.cast_skill())[0].character_states[ID].discipline


# ---- 灵剑星扩散 -----------------------------------------------------------------------------

def swirl_state(**extra):
    return mode(radiance='stellar_swirl', essence_progress=18, **extra)


@pytest.mark.parametrize('level,converted', [(1, 0), (2, 1), (3, 5)])
def test_blades_convert_in_stellar_swirl_radiance(level, converted):
    _, result = step(request(state=swirl_state(level=level)), v.cast_windborne())
    stellar = [d for d in result.damages if isinstance(d, ReactionDamageResult)]
    assert len(stellar) == converted and {d.breakdown.reaction for d in stellar} <= {Reaction.STELLAR_SWIRL}
    _, conduct = step(request(state=mode(level=level, essence_progress=18, radiance='stellar_conduct')), v.cast_windborne())
    assert not any(isinstance(d, ReactionDamageResult) for d in conduct.damages)


def test_burst_blade_converts_and_keeps_a1_multiplier():
    _, base = step(request(ascension=0, state=VesnaState(radiance='stellar_swirl')), v.cast_burst())
    _, boosted = step(request(state=VesnaState(radiance='stellar_swirl', discipline=[1], next_layer=2)), v.cast_burst())
    assert isinstance(base.damages[0], ReactionDamageResult)
    assert boosted.damages[0].breakdown.reaction == Reaction.STELLAR_SWIRL
    assert boosted.damages[0].non_critical > base.damages[0].non_critical * 1.15


def modifiers(r):
    damage = ReactionDamageRequest(reaction=Reaction.STELLAR_SWIRL, element='cryo', origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=SHENHE)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: (c.modifiers[-1] if c.modifiers else None) for c in damage.contributors}


@pytest.mark.parametrize('cons,in_mode', [(0, False), (1, True), (1, False), (6, False)])
def test_stellar_swirl_modifiers(cons, in_mode):
    r = request(cons, attack=1600, state=VesnaState(mode=in_mode))
    mods = modifiers(r)
    attack = resolve_member_stats(r, 0)['attack']
    assert mods[SHENHE].base_damage_bonus == pytest.approx(min(14, attack / 100 * .7) / 100)
    assert mods[ID].damage_bonus == pytest.approx(.2 if cons >= 1 and in_mode else 0)
    assert mods[ID].elevation == pytest.approx(.2 if cons >= 6 else 0)
    assert mods[SHENHE].damage_bonus == 0 and mods[SHENHE].elevation == 0
    conduct = ReactionDamageRequest(reaction=Reaction.STELLAR_CONDUCT, element='cryo', origin='direct',
                                    contributors=[ReactionContributor(source_id=ID)])
    mechanics.prepare_reaction_damage(r, conduct, ActionEffects())
    assert not conduct.contributors[0].modifiers


def test_reaction_capabilities_enable_only_stellar_swirl():
    (context,) = mechanics.reaction_capabilities(request())
    assert context.enabled_variants == {Reaction.STELLAR_SWIRL}
    assert context.radiance == {ID: {Reaction.STELLAR_SWIRL}}


# ---- 突破四 ---------------------------------------------------------------------------------

@pytest.mark.parametrize('cons,partner,attack,mastery', [(0, 'shenhe', 12, 0), (0, 'xingqiu', 6, 25),
                                                         (4, 'xingqiu', 18, 75)])
def test_a4_by_party_elements(cons, partner, attack, mastery):
    r = request(cons, partner=partner, state=VesnaState(radiance='stellar_swirl'))
    a4 = {b.name: b for b in collect_character_buffs(r, 0)}['理典·冬之凯风']
    assert a4.attack_percent == pytest.approx(attack / 100) and a4.elemental_mastery == mastery
    assert not collect_character_buffs(request(state=VesnaState()), 0)
    assert not collect_character_buffs(request(ascension=3, state=VesnaState(radiance='stellar_swirl')), 0)


# ---- 六命 -----------------------------------------------------------------------------------

def test_c6_transpose_after_max_level_cast():
    r, _ = step(request(6, state=mode(level=3, essence_progress=12)), v.cast_windborne())
    assert state(r).transpose_ready
    after, result = step(r, v.cast_normal_attack(1))
    assert multipliers(result) == [pytest.approx(1.5), pytest.approx(2.0), pytest.approx(param('combat2', 'param10', 13))]
    assert not state(after).transpose_ready
    assert multipliers(step(r, v.cast_skill())[1])[:2] == [pytest.approx(1.5), pytest.approx(2.0)]
    assert not state(expire_vesna(r, 'transpose')).transpose_ready
    with pytest.raises(ValueError, match='Transposition'):
        step(request(5, state=mode()), v.cast_transpose())
    r, _ = step(request(5, state=mode(level=3, essence_progress=12)), v.cast_windborne())
    assert not state(r).transpose_ready


def test_state_roundtrip():
    st = VesnaState(mode=True, essence_progress=7, level=3, max_level_casts=2, discipline=[3, 5], next_layer=6,
                    radiance='stellar_swirl', transpose_ready=True)
    assert VesnaState.model_validate_json(st.model_dump_json()) == st
    with pytest.raises(ValueError):
        VesnaState(discipline=[2, 2], next_layer=3)


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, partner='shenhe'):
    r = BattleRequest(party=[PartyMember(character=load_character('vesna'), constellation=cons),
                             PartyMember(character=load_character(partner))],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action, actor=None):
    return ActionCommand(action=action, actor=actor)


def damages(out):
    return [e for e in out.logs if e.kind == 'damage']


def test_battle_pinions_follow_normal_attacks():
    out = battle(0, [act('skill'), act('normal'), act('normal'), act('normal'), Wait(frames=30)])
    assert out.completed, out.error
    names = Counter(e.details['skill'] for e in damages(out))
    assert names['操典·制胜有道 · 风翎伤害'] == 4
    assert out.final_state['characters'][str(ID)]['essence_progress'] == 16


def test_battle_windborne_levels_and_mode_exit():
    steps = [act('skill'), act('skill'), act('skill'), *[act('normal')] * 6, act('skill'), act('normal'),
             act('normal'), act('normal'), act('skill'), act('burst'), act('skill'), Wait(frames=60)]
    out = battle(0, steps)
    assert out.completed, out.error
    names = Counter(e.details['skill'] for e in damages(out))
    assert names['操典·制胜有道 · 翔风剑一阶伤害'] == 1 and names['操典·制胜有道 · 翔风剑二阶灵剑伤害'] == 1
    assert names['操典·制胜有道 · 翔风剑三阶灵剑最终段伤害'] == 3
    final = out.final_state['characters'][str(ID)]
    assert not final['mode'] and final['essence_progress'] == 0


def test_battle_cancelled_last_windborne_still_ends_mode():
    # 最后一次三阶翔风剑被普攻取消：动作不结束，由下一动作退出巡风列装（普攻不再唤出风翎）。
    steps = [act('skill'), act('skill'), act('skill'), *[act('normal')] * 6, act('skill'), act('normal'),
             act('normal'), act('normal'), act('skill'), act('burst'), act('skill'), act('normal'), act('normal'),
             Wait(frames=60)]
    out = battle(1, steps)
    assert out.completed, out.error
    final = out.final_state['characters'][str(ID)]
    assert final['mode'] and final['max_level_casts'] == 3
    out = battle(0, steps)
    assert out.completed, out.error
    final = out.final_state['characters'][str(ID)]
    assert not final['mode'] and final['essence_progress'] == 0
    last = max(e.frame for e in damages(out) if '翔风剑三阶灵剑最终段' in e.details['skill'])
    assert not [e for e in damages(out) if e.frame > last and '风翎' in e.details['skill']]


def test_battle_mode_expires_after_fifteen_seconds():
    out = battle(0, [act('skill'), Wait(frames=15 * 60 + 30)])
    assert out.completed, out.error
    assert not out.final_state['characters'][str(ID)]['mode']


def test_battle_cryo_swirl_converts_blades():
    out = battle(0, [Swap(actor='shenhe'), act('skill'), Swap(actor='vesna'), act('skill'), act('burst'), Wait(frames=120)])
    assert out.completed, out.error
    swirl = [e for e in damages(out) if e.details['reaction'] == 'stellar_swirl']
    assert any('灵剑星扩散' in e.details['skill'] for e in swirl)
    assert out.logs and any(e.kind == 'radiance' for e in out.logs)


def test_battle_swap_clears_discipline():
    out = battle(0, [act('burst'), Swap(actor='shenhe'), Wait(frames=10)])
    assert out.completed, out.error
    assert out.final_state['characters'][str(ID)]['discipline'] == []


def particle_frames(out):
    return [e.frame for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]


def test_battle_particles_one_per_hit_with_shared_cooldown():
    # 战技、风翎、翔风剑与爆发命中各产 1 个微粒，共用 2.5 秒冷却（ellen.wiki）。
    out = battle(0, [act('skill'), *[act('normal')] * 6, act('skill'), act('skill'), act('burst'), Wait(frames=200)])
    assert out.completed, out.error
    frames = particle_frames(out)
    assert len(frames) >= 2
    assert all(e.details['count'] == 1 and e.details['element'] == 'anemo'
               for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID)
    assert all(b - a >= 150 for a, b in zip(frames, frames[1:]))
    # 只施放战技：仅首段命中产 1 个。
    assert len(particle_frames(battle(0, [act('skill'), Wait(frames=120)]))) == 1


def test_battle_normal_attacks_outside_mode_do_not_generate_particles():
    out = battle(0, [*[act('normal')] * 6, Wait(frames=30)])
    assert out.completed, out.error
    assert particle_frames(out) == []


def test_transpose_shares_pinion_attachment(monkeypatch):
    from types import SimpleNamespace
    from gi_simulator.models.battle import ActionTiming
    from gi_simulator.skills.vesna import battle as vb
    monkeypatch.setattr(vb, 'sync_radiance', lambda ctx: None)
    timing = ActionTiming(duration_frames=40, hit_frames=[15, 30])
    vb.adjust_timing(SimpleNamespace(state=VesnaState(transpose_ready=True)), 'transpose', None, timing, {})
    assert timing.hit_applications == {0: vb.FEATHER_ICD, 1: vb.FEATHER_ICD}
