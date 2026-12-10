"""神里绫华：固定数据、霰步附魔、冰华、霜见雪关扉、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.ayaka import actions as a
from gi_simulator.skills.ayaka.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.ayaka.mechanics import build_effects, expire_ayaka
from gi_simulator.skills.ayaka.models import AyakaState
from gi_simulator.skills.ayaka.validation import validate_data

ID = 10000002
FIXTURES = Path(__file__).with_name('fixtures') / 'ayaka'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['kamisatoayaka']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=a.cast_skill(), party=[
        PartyMember(character=load_character('kamisatoayaka', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if state is not None:
        r.character_states[ID] = state
    return r


def member_buffs(r, name):
    return [e.buff for e in r.party[0].buffs if getattr(e, 'buff', e).name == name]


def elements(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0})
    return [d.element for d in build_effects(r).damages]


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('kamisatoayaka')
    assert registration.energy_max == 80 and registration.constellation_id == 201
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [n for n, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, element, _ = DEFINITION.components[key].rule
    skill = a.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == (Element.NONE if element == 'none' else Element.CRYO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/kamisatoayaka.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('298%', '300%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_hit_counts_and_talent_levels():
    _, n4 = step(request(), a.cast_normal_attack(4))
    assert [d.breakdown.skill_multiplier for d in n4.damages] == [pytest.approx(param('combat1', 'param4'))] * 3
    _, ca = step(request(), a.cast_charged_attack())
    assert [d.breakdown.skill_multiplier for d in ca.damages] == [pytest.approx(param('combat1', 'param8'))] * 3
    # 三命提升爆发、五命提升战技。
    _, skill = step(request(5), a.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', 13))
    r, _ = step(request(3), a.cast_burst())
    assert r.character_states[ID].frostflake_level == 13


# ---- 霰步与附魔、突破四 ------------------------------------------------------------------

def test_senho_infuses_and_grants_a4():
    r, senho = step(request(), a.cast_senho())
    assert senho.damages[0].expected == 0 and senho.damages[0].breakdown.skill_multiplier == 0
    assert r.character_states[ID].infusion
    assert ('ayaka.infusion', 5) in {(e.key, e.duration) for e in senho.state_events}
    bonus = member_buffs(r, '寒天宣命祝词')
    assert bonus and bonus[0].elemental_damage_bonus[Element.CRYO] == pytest.approx(0.18)
    assert elements(r, a.cast_normal_attack(1)) == [Element.CRYO]
    assert elements(r, a.cast_charged_attack()) == [Element.CRYO] * 3
    # 附魔结束后恢复物理伤害。
    assert elements(expire_ayaka(r, 'infusion'), a.cast_normal_attack(1)) == [Element.NONE]


def test_a4_requires_ascension_and_a_landed_hit():
    r, _ = step(request(ascension=1), a.cast_senho())
    assert not member_buffs(r, '寒天宣命祝词')
    r, _ = step(request(), a.cast_senho(), hit=False)
    assert not member_buffs(r, '寒天宣命祝词')


# ---- 冰华与突破一 ---------------------------------------------------------------------------

def test_skill_grants_a1_for_normal_and_charged():
    r, skill = step(request(), a.cast_skill())
    assert elements(r, a.cast_skill()) == [Element.CRYO]
    a1 = [e for e in skill.applied_effects if e.effect_id == 'ayaka.a1']
    assert a1 and a1[0].duration == 6
    assert a1[0].buff.damage_bonus == pytest.approx(0.3) and set(a1[0].buff.damage_types) == {'normal', 'charged'}
    _, none = step(request(ascension=0), a.cast_skill())
    assert not none.applied_effects


# ---- 霜见雪关扉、二命、四命 ---------------------------------------------------------------------

def test_burst_describes_snapshotted_cuts_and_bloom():
    r, burst = step(request(), a.cast_burst())
    assert not burst.damages
    assert {p.effect_id: p.snapshot for p in burst.periodic_effects} == {
        'ayaka.frostflake_cut': True, 'ayaka.frostflake_bloom': True}
    r, cut = step(r, a.cast_frostflake_cut())
    assert len(cut.damages) == 1
    assert cut.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    r, bloom = step(r, a.cast_frostflake_bloom())
    assert bloom.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    assert not r.character_states[ID].frostflake_active
    with pytest.raises(ValueError, match='Frostflake'):
        step(r, a.cast_frostflake_cut())


def test_c2_minis_deal_twenty_percent_and_c4_shreds_after_damage():
    r, _ = step(request(4), a.cast_burst())
    r, cut = step(r, a.cast_frostflake_cut())
    main, *minis = cut.damages
    assert len(minis) == 2
    for mini in minis:
        assert mini.breakdown.talent_multiplier == pytest.approx(0.2)
        assert mini.expected == pytest.approx(main.expected * 0.2)
    shred = [e for e in cut.applied_effects if e.effect_id == 'ayaka.c4']
    assert shred and shred[0].target == 'enemy' and shred[0].duration == 6
    assert shred[0].buff.defense_shred == pytest.approx(0.3)


# ---- 六命 ---------------------------------------------------------------------------------------

def test_c6_charged_bonus_clears_and_returns():
    r, ca = step(request(6), a.cast_charged_attack())
    assert all(d.expected > 0 for d in ca.damages)
    state = r.character_states[ID]
    assert state.c6_ready and state.c6_clearing
    assert ('ayaka.c6_clear', 0.5) in {(e.key, e.duration) for e in ca.state_events}
    _, plain = step(request(0), a.cast_charged_attack())
    # 同一次重击三段都在清除之前，均享受 298% 增伤。
    bonus = ca.damages[0].expected / plain.damages[0].expected
    assert all(d.expected / p.expected == pytest.approx(bonus) for d, p in zip(ca.damages, plain.damages))
    cleared = expire_ayaka(r, 'c6_clear')
    assert not cleared.character_states[ID].c6_ready
    _, after = step(cleared, a.cast_charged_attack())
    assert after.damages[0].expected == pytest.approx(plain.damages[0].expected)
    assert expire_ayaka(cleared, 'c6_ready').character_states[ID].c6_ready
    with pytest.raises(ValueError, match='constellation 6'):
        step(request(5, state=AyakaState(c6_ready=True)), a.cast_skill())


# ---- 按帧战斗 -------------------------------------------------------------------------------------

def battle(cons, steps, seed=0):
    r = BattleRequest(party=[PartyMember(character=load_character('kamisatoayaka'), constellation=cons),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', seed=seed,
                      equipment_states={ID: {'energy': 80}})
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damages(out):
    return [(e.frame, e.details['skill'], e.details['element']) for e in out.logs if e.kind == 'damage']


def test_battle_dash_is_senho_and_infuses_for_five_seconds():
    out = battle(0, [act('dash'), act('normal'), Wait(frames=300), act('normal')])
    assert out.completed, out.error
    hits = damages(out)
    assert hits[0] == (20, '神里流·霰步', 'cryo')
    aura = [e for e in out.logs if e.kind == 'aura' and e.frame == 20]
    assert aura and aura[0].details['aura_units'] == 1
    assert hits[1][2] == 'cryo' and hits[2][2] == 'none'
    assert next(e.frame for e in out.logs if e.kind == 'state_expire') == 320


def test_battle_burst_cuts_and_bloom_schedule():
    out = battle(2, [act('burst'), Wait(frames=420)])
    assert out.completed, out.error
    cuts = [f for f, name, _ in damages(out) if name == '神里流·霜灭 · 切割伤害']
    assert cuts == [104 + 15 * i for i in range(19)]
    assert [f for f, name, _ in damages(out) if name.startswith('神里流·霜灭 · 绽放伤害')] == [404] * 3
    minis = [f for f, name, _ in damages(out) if name == '神里流·霜灭 · 切割伤害·三重雪关扉']
    assert len(minis) == 38
    snapshots = [e for e in out.logs if e.kind == 'stat_snapshot']
    assert {e.frame for e in snapshots} == {104}
    # 所有霜见雪关扉伤害（含二命小关扉）共用一组元素附着冷却：2.5 秒内每三次命中附着一次。
    aura = [e.frame for e in out.logs if e.kind == 'aura']
    assert aura[:3] == [104, 119, 134]  # 二命每跳三次命中，第 4、7 次命中各附着一次


def test_battle_skill_particles_and_c1_cooldown_cut():
    out = battle(1, [act('skill'), act('dash')] + [act('normal')] * 5)
    assert out.completed, out.error
    spawn = [e for e in out.logs if e.kind == 'particles_spawn']
    assert len(spawn) == 1 and spawn[0].frame == 33 and spawn[0].details['count'] in (4, 5)
    reduced = [e for e in out.logs if e.kind == 'cooldown' and e.details.get('reduced')]
    assert reduced and all(e.details['reduced'] == 18 for e in reduced)
    assert min(e.details['ready_frame'] for e in reduced) < 600
    no_c1 = battle(0, [act('skill'), act('dash')] + [act('normal')] * 5)
    assert not [e for e in no_c1.logs if e.kind == 'cooldown' and e.details.get('reduced')]


def test_battle_c6_returns_ten_seconds_after_clearing():
    out = battle(6, [act('charged_attack'), Wait(frames=500), act('charged_attack'), Wait(frames=120),
                     act('charged_attack')])
    assert out.completed, out.error
    amounts = [round(e.details['amount']) for e in out.logs if e.kind == 'damage']
    first, second, third = amounts[0:3], amounts[3:6], amounts[6:9]
    # 第一次重击在第 27 帧命中，57 帧清除，657 帧恢复；第二次（598 帧起）没有增伤，第三次有。
    assert first == third and second[0] < first[0]
