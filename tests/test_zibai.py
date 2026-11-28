"""兹白：固定数据、月转时隙与时隙浮光、灵驹飞踏、直接月结晶修正、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.zibai import actions as zb
from gi_simulator.skills.zibai.definition import DEFINITION
from gi_simulator.skills.zibai.mechanics import build_effects
from gi_simulator.skills.zibai.models import ZibaiState
from gi_simulator.skills.zibai.validation import validate_data

ID = 10000126
COLUMBINA = resolve_character_id('columbina')
FIXTURES = Path(__file__).with_name('fixtures') / 'zibai'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['zibai']
LEVELS = {0: 20, 1: 40, 4: 70, 6: 90}  # 突破阶段对应的等级


def zibai(ascension=6):
    return load_character('zibai', level=LEVELS[ascension], ascension=ascension)


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


# ---- 数据 ---------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('zibai')
    assert registration.energy_max == 60 and registration.constellation_id == 12601
    assert registration.skill_casts == ('skill_stride',)
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, element, scaling = DEFINITION.components[key].rule
    skill = DEFINITION.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    expected = (Element.GEO, 'defense') if combat in ('combat2', 'combat3') else (Element.NONE, 'attack')
    assert (skill.element, skill.scaling_stat.value) == expected


@pytest.mark.parametrize('kind, part, old, new', [
    ('talents', 'passive1', '60%', '70%'), ('talents', 'passive3', '0.7%', '0.8%'),
    ('talents', 'combat3', '1.7秒', '2秒'), ('constellations', 'c6', '1.6%', '2%')])
def test_validation_rejects_changed_assumptions(tmp_path, kind, part, old, new):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / f'ChineseSimplified/{kind}/zibai.json'
    data = json.loads(path.read_text())
    data[part]['description'] = data[part]['description'].replace(old, new)
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match=part):
        validate_data(tmp_path)


# ---- 显式接口 -----------------------------------------------------------------------------------

def request(cons=0, ascension=6, state=None, partners=('furina',)):
    party = [PartyMember(character=zibai(ascension), constellation=cons),
             *(PartyMember(character=load_character(p)) for p in partners)]
    return ActionRequest(action=zb.cast_skill(), party=party, character_states={ID: state or ZibaiState()})


def run(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True})
    return r, build_effects(r)


def keys(effects):
    return [(e.key, e.operation, e.duration) for e in effects.state_events]


def defense(r):
    return resolve_member_stats(r, 0)['defense']


@pytest.mark.parametrize('cons, ascension, radiance, events', [
    (0, 0, 20, [('zibai.phase', 'refresh', 15)]),
    (0, 6, 20, [('zibai.phase', 'refresh', 15), ('zibai.descent', 'refresh', 4)]),
    (1, 6, 100, [('zibai.phase', 'refresh', 15), ('zibai.descent', 'refresh', 4), ('zibai.c1', 'refresh', 15)]),
])
def test_skill_enters_phase_shift(cons, ascension, radiance, events):
    r, effects = run(request(cons, ascension, ZibaiState(radiance=20)), zb.cast_skill())
    state = r.character_states[ID]
    assert state.phase_shift and state.strides == 0 and state.descent == (ascension >= 1)
    assert state.radiance == radiance  # 浮光不在进入模式时清零（gcsim）；一命获得 100 点
    assert state.c1_pending == (cons >= 1) and not effects.damages
    assert keys(effects) == events
    with pytest.raises(ValueError, match='skill_stride'):
        run(r, zb.cast_skill())
    with pytest.raises(ValueError, match='phase_'):
        run(r, zb.cast_normal(1))


def test_phase_attacks_use_skill_level_and_gleam_extra():
    state = ZibaiState(phase_shift=True)
    _, effects = run(request(cons=3, state=state), zb.cast_normal(3, phase=True))
    assert [d.multiplier for d in effects.damages] == pytest.approx(
        [param('combat2', 'param8', 13), param('combat2', 'param9', 13)])
    _, effects = run(request(state=state), zb.cast_normal(4, phase=True))
    assert len(effects.damages) == 1  # 月兆只有兹白一人：不是满辉
    _, effects = run(request(state=state, partners=('columbina',)), zb.cast_normal(4, phase=True))
    assert [d.reaction_damage for d in effects.damages] == [None, Reaction.LUNAR_CRYSTALLIZE]
    with pytest.raises(ValueError, match='Phase Shift|月转时隙'):
        run(request(), zb.cast_charged(phase=True))


def test_stride_costs_and_ends_phase_after_max_uses():
    r, effects = run(request(state=ZibaiState(phase_shift=True, radiance=90)), zb.cast_stride())
    state = r.character_states[ID]
    assert state.radiance == 20 and state.strides == 1 and state.phase_shift
    assert [d.multiplier for d in effects.damages] == pytest.approx(
        [param('combat2', 'param1'), param('combat2', 'param2')])
    assert [d.reaction_damage for d in effects.damages] == [None, Reaction.LUNAR_CRYSTALLIZE]
    with pytest.raises(ValueError, match='70 Phase Shift Radiance'):
        run(r, zb.cast_stride())
    r, effects = run(request(state=ZibaiState(phase_shift=True, radiance=80, strides=3)), zb.cast_stride())
    assert not r.character_states[ID].phase_shift and ('zibai.phase', 'clear', None) in keys(effects)
    r, _ = run(request(cons=1, state=ZibaiState(phase_shift=True, radiance=80, strides=3)), zb.cast_stride())
    assert r.character_states[ID].phase_shift  # 一命至多 5 次
    with pytest.raises(ValueError, match='requires the'):
        run(request(state=ZibaiState(radiance=100)), zb.cast_stride())


def test_c6_consumes_all_radiance_and_elevates():
    r, effects = run(request(cons=6, state=ZibaiState(phase_shift=True, radiance=100)), zb.cast_stride())
    state = r.character_states[ID]
    assert state.radiance == 0 and state.c6_elevation == pytest.approx(30 * 1.6)
    assert ('zibai.c6', 'refresh', 3) in keys(effects)


def stride_damage(r):
    r = r.model_copy(deep=True, update={'action': zb.cast_stride(), 'caster_index': 0, 'active_index': 0})
    return calculate_action(r).damages[1]


def modifier_total(damage, field):
    return damage.contributions[0].modifiers.get(field, 0)


@pytest.mark.parametrize('cons, partners, ratio', [
    (0, ('furina',), .6), (2, ('furina',), .6), (2, ('columbina',), 5.5)])
def test_a1_descent_adds_defense_to_second_stride_hit(cons, partners, ratio):
    r = request(cons, state=ZibaiState(phase_shift=True, radiance=100, descent=True), partners=partners)
    damage = stride_damage(r)
    assert modifier_total(damage, 'additive_base_damage') == pytest.approx(ratio * defense(r))
    without = stride_damage(request(cons, state=ZibaiState(phase_shift=True, radiance=100), partners=partners))
    assert modifier_total(without, 'additive_base_damage') == 0
    # 月兆祝赐：每 100 点防御力提升 0.7% 基础伤害，至多 14%（二命模式中再加 30% 月结晶伤害）。
    if partners == ('furina',):  # 哥伦比娅另有自己的月结晶基础伤害提升
        assert modifier_total(damage, 'base_damage_bonus') == pytest.approx(min(.14, defense(r) / 100 * .007))
    assert modifier_total(damage, 'damage_bonus') == pytest.approx(.3 if cons >= 2 else 0)


def test_c1_first_stride_bonus_is_consumed_once():
    r = request(cons=1, state=ZibaiState(phase_shift=True, radiance=100, c1_pending=True))
    r = r.model_copy(update={'action': zb.cast_stride(), 'caster_index': 0, 'active_index': 0})
    result = calculate_action(r)
    assert modifier_total(result.damages[1], 'damage_bonus') == pytest.approx(2.2)
    after = apply_action_result(r, result)
    assert not after.character_states[ID].c1_pending
    after.character_states[ID].radiance = 100
    assert modifier_total(stride_damage(after), 'damage_bonus') == 0


def test_c4_splendor_from_stride_hit_boosts_next_extra_hit():
    r = request(cons=4, state=ZibaiState(phase_shift=True, radiance=100), partners=('columbina',))
    r = r.model_copy(update={'action': zb.cast_stride(), 'caster_index': 0, 'active_index': 0})
    after = apply_action_result(r, calculate_action(r))
    assert after.character_states[ID].splendor
    n4 = after.model_copy(update={'action': zb.cast_normal(4, phase=True)})
    boosted = calculate_action(n4)
    plain = calculate_action(n4.model_copy(deep=True, update={'character_states': {ID: ZibaiState(phase_shift=True)}}))
    assert boosted.damages[1].expected == pytest.approx(plain.damages[1].expected * 2.5)
    assert boosted.damages[0].expected == pytest.approx(plain.damages[0].expected)
    assert not apply_action_result(n4, boosted).character_states[ID].splendor


def test_c6_elevation_applies_only_to_zibai_contribution():
    r = request(cons=6, state=ZibaiState(phase_shift=True, radiance=100, c6_elevation=48))
    assert modifier_total(stride_damage(r), 'elevation') == pytest.approx(.48)
    assert modifier_total(stride_damage(request(state=ZibaiState(phase_shift=True, radiance=100))), 'elevation') == 0


def test_a4_counts_other_geo_and_hydro_members():
    partners = ('furina', 'columbina', 'navia')  # 两名水元素、一名岩元素
    with_a4 = request(ascension=4, partners=partners)
    without = request(ascension=1, partners=partners).model_copy(update={'party': [
        with_a4.party[0].model_copy(update={'character': with_a4.party[0].character.model_copy(
            update={'ascension': 1})}), *with_a4.party[1:]]})
    a, b = resolve_member_stats(with_a4, 0), resolve_member_stats(without, 0)
    assert a['elemental_mastery'] - b['elemental_mastery'] == pytest.approx(120)
    assert a['defense'] - b['defense'] == pytest.approx(with_a4.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_DEFENSE].value * .15)
    alone = request(ascension=4, partners=('bennett',))
    assert resolve_member_stats(alone, 0)['elemental_mastery'] == 0


def test_burst_extends_phase_only_when_active():
    _, effects = run(request(state=ZibaiState(phase_shift=True)), zb.cast_burst())
    assert keys(effects) == [('zibai.phase', 'extend', 1.7)]
    assert [d.reaction_damage for d in effects.damages] == [None, Reaction.LUNAR_CRYSTALLIZE]
    _, effects = run(request(), zb.cast_burst())
    assert not effects.state_events


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, *, cons=0, partners=('furina',), ascension=6):
    party = [PartyMember(character=zibai(ascension), constellation=cons),
             *(PartyMember(character=load_character(p)) for p in partners)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected'))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=ID):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def starts(out, actor=ID):
    return [(e.frame, e.details['action']) for e in logs(out, 'action_start', actor) if not e.details.get('background')]


def final(out):
    return out.final_state['characters'][str(ID)]


def test_phase_radiance_ticks_cooldown_and_expiry():
    out = battle([act('skill'), Wait(frames=100)])
    # 第 18 帧进入模式，之后每 6 帧 1 点；动作 52 帧后再等待 100 帧，在第 152 帧结束。
    assert final(out)['phase_shift'] and final(out)['radiance'] == len(range(18, 152, 6))
    cooldown = next(e for e in logs(out, 'cooldown') if e.details['action'] == 'skill')
    assert cooldown.details['ready_frame'] == 18 + 1080
    out = battle([act('skill'), Wait(frames=900)])
    expire, = [e for e in logs(out, 'state_expire') if e.details['key'] == 'zibai.phase']
    assert expire.frame == 918 and not final(out)['phase_shift'] and final(out)['radiance'] == 100


def test_stride_timing_and_burst_extension():
    out = battle([act('skill'), Wait(frames=600), act('skill'), act('burst'), Wait(frames=400)])
    assert [a for _, a in starts(out)] == ['skill', 'skill_stride', 'burst']
    stride_start = starts(out)[1][0]
    hits = [(e.frame, e.details.get('reaction')) for e in logs(out, 'damage')]
    assert hits[:2] == [(stride_start + 30, None), (stride_start + 34, 'lunar_crystallize')]
    expire, = [e for e in logs(out, 'state_expire') if e.details['key'] == 'zibai.phase']
    assert expire.frame == 918 + 102  # 爆发延长 1.7 秒


def test_swap_ends_phase_and_resets_combo():
    out = battle([act('skill'), act('normal'), Swap(actor='furina'), Swap(actor='zibai'), act('normal'),
                  Wait(frames=30)])
    assert [a for _, a in starts(out)] == ['skill', 'phase_normal_attack_1', 'normal_attack_1']
    assert not final(out)['phase_shift']


@pytest.mark.parametrize('cons, expected', [(0, 'phase_normal_attack_1'), (4, 'phase_normal_attack_3')])
def test_c4_keeps_normal_combo_through_stride(cons, expected):
    steps = [act('skill'), act('normal'), act('normal'), Wait(frames=400), act('skill'), act('normal')]
    out = battle(steps, cons=cons)
    assert [a for _, a in starts(out)][-2:] == ['skill_stride', expected]


def test_lunar_crystallize_radiance_and_harmony_descent():
    # 芙宁娜挂水后兹白的模式攻击触发月结晶：月转时隙中获得 35 点浮光（4 秒一次），三次月结晶触发谐奏。
    steps = [Swap(actor='furina'), act('skill'), Swap(actor='zibai'), act('skill'), act('normal'), act('normal'),
             act('normal'), act('normal'), Wait(frames=60)]
    out = battle(steps, partners=('furina', 'columbina'))
    reactions = [e for e in logs(out, 'reaction', None) if e.details['reaction'] == 'lunar_crystallize']
    assert reactions
    harmony = [e for e in logs(out, 'reaction_construct', None) if e.details.get('operation') == 'harmony']
    descents = [e for e in out.logs if e.kind == 'state' and e.details.get('key') == 'zibai.descent']
    assert len(descents) == 1 + len(harmony)


def test_particles_come_from_phase_hits():
    out = battle([act('skill')] + [act('normal')] * 8 + [Wait(frames=200)])
    spawns = logs(out, 'particles_spawn')
    assert spawns and all(e.details['element'] == 'geo' and e.details['count'] == 1 for e in spawns)
    assert all(b.frame - a.frame >= 120 for a, b in zip(spawns, spawns[1:]))
