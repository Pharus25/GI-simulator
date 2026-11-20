"""砂糖：固定数据、战技与大型风灵、元素转化、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.sucrose import actions as s
from gi_simulator.skills.sucrose import mechanics
from gi_simulator.skills.sucrose.definition import DEFINITION, MECHANISMS, field_frames, field_ticks
from gi_simulator.skills.sucrose.mechanics import absorb_element, expire_sucrose
from gi_simulator.skills.sucrose.models import SucroseState
from gi_simulator.skills.sucrose.validation import validate_data

ID = 10000043
FIXTURES = Path(__file__).with_name('fixtures') / 'sucrose'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['sucrose']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, team=('xingqiu', 'shenhe', 'kaedeharakazuha')):
    level = {6: 90, 4: 70, 3: 60, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=s.cast_skill(), party=[
        PartyMember(character=load_character('sucrose', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in team)])
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('sucrose')
    assert registration.energy_max == 80 and registration.constellation_id == 4301
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    skill = s.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type and skill.element == Element.ANEMO


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/sucrose.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('1-7秒', '1-5秒')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


@pytest.mark.parametrize('cons,ticks', [(0, 3), (1, 3), (2, 4), (6, 4)])
def test_field_ticks(cons, ticks):
    assert field_ticks(cons) == ticks
    assert field_frames(cons) == 137 + (ticks - 1) * 113 + 1


# ---- 战技、爆发与元素转化 -------------------------------------------------------------------------

def test_skill_and_attacks():
    _, result = step(request(), s.cast_skill())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    _, result = step(request(), s.cast_charged_attack())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', 'param5'))


def test_burst_field_and_absorption():
    r, result = step(request(), s.cast_burst())
    assert not result.damages and state(r).field_active and state(r).field_level == 10
    assert result.periodic_effects[0].effect_id == 'sucrose.field'
    r, tick = step(r, s.cast_field_tick())
    assert [d.breakdown.skill_multiplier for d in tick.damages] == [pytest.approx(param('combat3', 'param1'))]
    r = absorb_element(r, 'hydro')
    assert state(absorb_element(r, 'pyro')).field_absorb == 'hydro'  # 只转化一次
    r, tick = step(r, s.cast_field_tick())
    assert len(tick.damages) == 2
    assert tick.damages[1].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    expired = expire_sucrose(r, 'field')
    assert not state(expired).field_active and state(expired).field_absorb is None
    with pytest.raises(ValueError):
        step(expired, s.cast_field_tick())
    with pytest.raises(ValueError):
        absorb_element(expired, 'hydro')
    with pytest.raises(ValueError):
        absorb_element(r, 'anemo')


def test_burst_level_uses_c5():
    r, _ = step(request(5), s.cast_burst())
    assert state(r).field_level == 13


# ---- 突破天赋 -------------------------------------------------------------------------------

def swirl(source, reaction=Reaction.SWIRL, elements=('anemo', 'hydro')):
    return ReactionEvent(source_id=source, reaction=reaction, elements=list(elements))


@pytest.mark.parametrize('reaction,elements,targets', [(Reaction.SWIRL, ('anemo', 'hydro'), [1]),
                                                      (Reaction.STELLAR_SWIRL, ('anemo', 'cryo'), [2])])
def test_a1_matching_element_mastery(reaction, elements, targets):
    out = ActionEffects()
    mechanics.on_swirl(request(), swirl(ID, reaction, elements), out)
    assert [e.target_index for e in out.applied_effects] == targets
    assert {e.buff.elemental_mastery for e in out.applied_effects} == {50}
    out = ActionEffects()
    mechanics.on_swirl(request(), swirl(10000047), out)
    assert not out.applied_effects
    out = ActionEffects()
    mechanics.on_swirl(request(ascension=0), swirl(ID), out)
    assert not out.applied_effects


def test_a4_shares_mastery_on_hit():
    r = request()
    mastery = resolve_member_stats(r, 0)['elemental_mastery']
    _, result = step(r, s.cast_skill())
    a4 = [e for e in result.applied_effects if e.effect_id == 'sucrose.a4']
    assert sorted(e.target_index for e in a4) == [1, 2, 3]
    assert a4[0].buff.elemental_mastery == pytest.approx(mastery * .2) and a4[0].duration == 8
    _, miss = step(r, s.cast_skill(), hit=False)
    assert not [e for e in miss.applied_effects if e.effect_id == 'sucrose.a4']
    _, normal = step(r, s.cast_normal_attack(1))
    assert not normal.applied_effects
    _, low = step(request(ascension=3), s.cast_skill())
    assert not low.applied_effects


# ---- 命座 ---------------------------------------------------------------------------------

def c6_buffs(r, index):
    return [b for b in collect_character_buffs(r, index) if b.name.startswith('混元熵增论')]


def test_c6_party_bonus_while_absorbed():
    r, _ = step(request(6), s.cast_burst())
    assert not c6_buffs(r, 1)
    r = absorb_element(r, 'hydro')
    for index in range(4):
        bonus = {b.name: b for b in collect_character_buffs(r, index)}['混元熵增论·hydro']
        assert bonus.elemental_damage_bonus == {Element.HYDRO: pytest.approx(.2)}
    assert not c6_buffs(expire_sucrose(r, 'field'), 1)
    r5, _ = step(request(5), s.cast_burst())
    assert not c6_buffs(absorb_element(r5, 'hydro'), 1)


def test_state_roundtrip():
    st = SucroseState(field_active=True, field_level=12, field_absorb='electro', c4_hits=5)
    assert SucroseState.model_validate_json(st.model_dump_json()) == st


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, team=('xingqiu', 'kaedeharakazuha'), seed=None):
    r = BattleRequest(party=[PartyMember(character=load_character('sucrose'), constellation=cons),
                             *(PartyMember(character=load_character(k)) for k in team)],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damages(out):
    return [e for e in out.logs if e.kind == 'damage']


def test_battle_field_ticks_and_absorb():
    out = battle(0, [Swap(actor='xingqiu'), act('skill'), Swap(actor='sucrose'), act('burst'), Wait(frames=420)])
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    ticks = [e.frame for e in damages(out) if '持续伤害' in e.details['skill']]
    assert ticks == [start + 137 + 113 * n for n in range(3)]
    absorbed = [e for e in damages(out) if '附加元素伤害' in e.details['skill']]
    assert len(absorbed) == 3 and {e.details['element'] for e in absorbed} == {'hydro'}
    assert not out.final_state['characters'][str(ID)]['field_active']


def test_battle_c2_extends_field():
    out = battle(2, [act('burst'), Wait(frames=520)])
    assert out.completed, out.error
    assert sum('持续伤害' in e.details['skill'] for e in damages(out)) == 4


def test_battle_c1_two_skill_charges():
    out = battle(1, [act('skill'), act('skill'), Wait(frames=10)])
    assert out.completed, out.error
    out = battle(0, [act('skill'), act('skill')])
    assert not out.completed and 'cooldown' in out.error


def test_battle_c4_reduces_skill_cooldown():
    # 四命含一命：两次可使用次数都在恢复时，第七次命中缩短排在最前的一次，其后排队的一次随之提前。
    out = battle(4, [act('skill'), act('skill'), *[act('normal')] * 7, Wait(frames=60)])
    assert out.completed, out.error
    reduced = [e for e in out.logs if e.kind == 'cooldown' and e.details.get('reduced')]
    assert len(reduced) == 1 and 60 <= reduced[0].details['reduced'] <= 420
    assert reduced[0].details['ready_frame'] == 9 + 900 - reduced[0].details['reduced']
    out = battle(3, [act('skill'), *[act('normal')] * 7, Wait(frames=60)])
    assert out.completed, out.error
    assert not [e for e in out.logs if e.kind == 'cooldown' and e.details.get('reduced')]


def test_battle_charged_attack_windup():
    out = battle(0, [act('charged_attack'), act('normal'), act('charged_attack'), Wait(frames=60)])
    assert out.completed, out.error
    # 首个重击含前摇；普攻之后的重击省去 15 帧。
    assert [e.frame for e in damages(out)] == [54, 69 + 17, 69 + 20 + 54 - 15]


# ---- 通用冷却缩短 ------------------------------------------------------------------------

def fake_context(frame, cooldowns, recharges, charges):
    from types import SimpleNamespace
    from gi_simulator.battle.context import BattleContext
    battle = SimpleNamespace(frame=frame, cooldowns=dict(cooldowns), recharges=dict(recharges), logs=[],
                             bindings=SimpleNamespace(charges=lambda owner, key: charges))
    battle.log = lambda kind, owner, **details: battle.logs.append(details)
    return BattleContext(battle, ID, 'test'), battle


def test_reduce_cooldown_single_use_and_charges():
    ctx, b = fake_context(100, {(ID, 'skill'): 500}, {}, 1)
    ctx.reduce_cooldown('skill', 120)
    assert b.cooldowns[ID, 'skill'] == 380
    ctx.reduce_cooldown('skill', 1000)
    assert b.cooldowns[ID, 'skill'] == 100
    ctx, b = fake_context(100, {(ID, 'skill'): 400}, {(ID, 'skill'): [400, 1300]}, 2)
    ctx.reduce_cooldown('skill', 120)
    assert b.recharges[ID, 'skill'] == [280, 1180] and b.cooldowns[ID, 'skill'] == 280
    # 超过当前一次的剩余时间：只完成当前一次，不溢出（gcsim 同）。
    ctx.reduce_cooldown('skill', 600)
    assert b.recharges[ID, 'skill'] == [1000] and b.cooldowns[ID, 'skill'] == 100
    ctx, b = fake_context(100, {}, {}, 1)
    ctx.reduce_cooldown('skill', 60)
    assert not b.logs


# ---- 魔导·秘仪 ---------------------------------------------------------------------------

def test_secret_rite_party_bonuses():
    r = request(team=('varka', 'xingqiu'))
    _, skill = step(r, s.cast_skill())
    rite = [e for e in skill.applied_effects if e.effect_id == 'sucrose.rite_skill']
    assert sorted(e.target_index for e in rite) == [0, 1, 2] and rite[0].duration == 15
    assert rite[0].buff.damage_bonus == pytest.approx(.0571428)
    assert set(rite[0].buff.damage_types) == {'normal', 'charged', 'plunge', 'skill', 'burst'}
    r6, burst = step(request(6, team=('varka', 'xingqiu')), s.cast_burst())
    rite = [e for e in burst.applied_effects if e.effect_id == 'sucrose.rite_burst']
    assert sorted(e.target_index for e in rite) == [0, 1] and rite[0].duration == 20
    r6 = absorb_element(r6, 'hydro')
    assert c6_buffs(r6, 1)[0].elemental_damage_bonus[Element.HYDRO] == pytest.approx(.285714)
    assert c6_buffs(r6, 2)[0].elemental_damage_bonus[Element.HYDRO] == pytest.approx(.2)
    _, plain = step(request(), s.cast_skill())
    assert not [e for e in plain.applied_effects if e.effect_id.startswith('sucrose.rite')]
