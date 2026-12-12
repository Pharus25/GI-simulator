"""行秋：固定数据、雨帘剑、虹剑势、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.skill import Skill
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.xingqiu import actions as x
from gi_simulator.skills.xingqiu.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.xingqiu.mechanics import expire_xingqiu
from gi_simulator.skills.xingqiu.models import XingqiuState
from gi_simulator.skills.xingqiu.validation import validate_data

ID = 10000025
KAEYA = 10000015
FIXTURES = Path(__file__).with_name('fixtures') / 'xingqiu'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['xingqiu']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, level=None, state=None):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=x.cast_skill(), party=[
        PartyMember(character=load_character('xingqiu', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('kaeya'))])
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, *, caster=0, active=None, **kwargs):
    update = {'action': action, 'caster_index': caster,
              'active_index': caster if active is None else active, 'hit': True}
    r = r.model_copy(deep=True, update={**update, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


TEST_HIT = Skill(name='test hit', multiplier=0, element='none', damage_type='normal')


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('xingqiu')
    assert registration.energy_max == 80 and registration.constellation_id == 2501
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = x.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.HYDRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/xingqiu.json'
    data = json.loads(path.read_text())
    data['combat2']['description'] = data['combat2']['description'].replace('24%', '30%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='combat2'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


# ---- 普攻、战技、突破四 ------------------------------------------------------------------

@pytest.mark.parametrize('n,hits', [(1, 1), (3, 2), (5, 2)])
def test_normal_attack_hits(n, hits):
    _, result = step(request(), x.cast_normal_attack(n))
    assert len(result.damages) == hits
    _, charged = step(request(), x.cast_charged_attack())
    assert len(charged.damages) == 2


@pytest.mark.parametrize('cons,swords,level', [(0, 3, 10), (1, 4, 10), (5, 4, 13)])
def test_skill_damage_and_rain_swords(cons, swords, level):
    r, result = step(request(cons), x.cast_skill())
    assert [d.breakdown.skill_multiplier for d in result.damages] == [
        pytest.approx(param('combat2', 'param1', level)), pytest.approx(param('combat2', 'param2', level))]
    state = r.character_states[ID]
    assert state.rain_swords == swords and state.skill_level == level
    assert ('xingqiu.rain_screen', 15) in {(e.key, e.duration) for e in result.state_events}


def test_a4_hydro_bonus_only_for_xingqiu():
    r, _ = step(request(), x.cast_skill())
    own = {b.name: b for b in collect_character_buffs(r, 0)}
    assert own['虚实工笔'].elemental_damage_bonus == {Element.HYDRO: pytest.approx(.2)}
    assert not collect_character_buffs(r, 1)
    low, _ = step(request(ascension=3), x.cast_skill())
    assert not collect_character_buffs(low, 0)


# ---- 雨帘剑：减伤、破碎、突破一治疗 ---------------------------------------------------------

def test_shatter_reduces_incoming_damage_and_queues_heal():
    r, _ = step(request(), x.cast_skill())
    r, hit = step(r, TEST_HIT, caster=1, incoming_damage=1000)
    # 等级 10 减伤比例 + 突破四水伤 20% 的 20% = 4% 额外减伤。
    reduction = param('combat2', 'param3') + .2 * .2
    assert hit.incoming_damage_multiplier == pytest.approx(1 - reduction)
    assert hit.incoming_damage_after_reduction == pytest.approx(1000 * (1 - reduction))
    state = r.character_states[ID]
    assert state.rain_swords == 2 and state.pending_heals == 1
    r, heal = step(r, x.cast_rain_sword_heal(), active=1)
    assert heal.healings[0].target_id == KAEYA
    hp = resolve_member_stats(r, 0)['hp']
    assert heal.healings[0].healing.amount == pytest.approx(.06 * hp)
    assert r.character_states[ID].pending_heals == 0
    with pytest.raises(ValueError, match='pending'):
        step(r, x.cast_rain_sword_heal())


def test_extra_reduction_is_capped():
    r = request()
    r.party[0].buffs.append(Buff(name='goblet', elemental_damage_bonus={'hydro': 200}))
    r, _ = step(r, x.cast_skill())
    _, hit = step(r, TEST_HIT, caster=1, incoming_damage=100)
    assert hit.incoming_damage_multiplier == pytest.approx(1 - param('combat2', 'param3') - .24)


def test_no_shatter_without_damage_off_field_or_swords():
    r, _ = step(request(), x.cast_skill())
    r, plain = step(r, TEST_HIT, caster=1)
    assert plain.incoming_damage_multiplier == 1 and r.character_states[ID].rain_swords == 3
    r, off = step(r, TEST_HIT, caster=1, active=0, incoming_damage=100)
    assert off.incoming_damage_multiplier == 1 and r.character_states[ID].rain_swords == 3
    _, none = step(request(), TEST_HIT, caster=1, incoming_damage=100)
    assert none.incoming_damage_multiplier == 1


def test_expiry_heals_per_remaining_sword_and_a1_gate():
    r, _ = step(request(), x.cast_skill())
    r, _ = step(r, TEST_HIT, caster=1, incoming_damage=100)
    expired = expire_xingqiu(r, 'rain_screen').character_states[ID]
    assert expired.rain_swords == 0 and expired.pending_heals == 3
    low, _ = step(request(ascension=0), x.cast_skill())
    low, _ = step(low, TEST_HIT, caster=1, incoming_damage=100)
    assert low.character_states[ID].pending_heals == 0
    with pytest.raises(ValueError):
        expire_xingqiu(r, 'unknown')


# ---- 虹剑势与命座 ---------------------------------------------------------------------

@pytest.mark.parametrize('cons,duration', [(0, 15), (2, 18)])
def test_burst_stance_keeps_swords_at_max(cons, duration):
    r, result = step(request(cons), x.cast_burst())
    assert not result.damages
    assert {(e.key, e.duration) for e in result.state_events} >= {('xingqiu.stance', duration), ('xingqiu.rain_screen', duration)}
    r, _ = step(r, TEST_HIT, caster=1, incoming_damage=100)
    assert r.character_states[ID].rain_swords == (4 if cons >= 1 else 3)
    assert r.character_states[ID].pending_heals == 1


@pytest.mark.parametrize('cons,pattern', [(0, [2, 3, 2, 3]), (6, [2, 3, 5, 2])])
def test_sword_rain_waves(cons, pattern):
    with pytest.raises(ValueError, match='Raincutter'):
        step(request(cons), x.cast_sword_rain())
    r, _ = step(request(cons), x.cast_burst())
    level = 13 if cons >= 3 else 10
    seen = []
    for _ in pattern:
        r, wave = step(r, x.cast_sword_rain())
        seen.append(len(wave.damages))
        assert all(d.breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', level)) for d in wave.damages)
        energy = [e.amount for e in wave.energy_events]
        assert energy == ([3] if len(wave.damages) == 5 else [])
    assert seen == pattern


def test_c2_shred_and_c4_skill_bonus():
    r, _ = step(request(4), x.cast_burst())
    r, wave = step(r, x.cast_sword_rain())
    shred = next(e for e in wave.applied_effects if e.effect_id == 'xingqiu.c2_shred')
    assert shred.duration == 4 and shred.buff.elemental_resistance_shred == {Element.HYDRO: pytest.approx(.15)}
    _, boosted = step(r, x.cast_skill())
    _, plain = step(request(4), x.cast_skill())
    assert boosted.damages[0].breakdown.talent_multiplier == pytest.approx(1.5)
    assert plain.damages[0].breakdown.talent_multiplier == pytest.approx(1)
    r1, _ = step(request(1), x.cast_burst())
    _, wave1 = step(r1, x.cast_sword_rain())
    assert not [e for e in wave1.applied_effects if e.effect_id == 'xingqiu.c2_shred']
    assert not expire_xingqiu(r, 'stance').character_states[ID].stance_active


def test_state_validation_and_roundtrip():
    with pytest.raises(ValueError, match='maximum'):
        calculate_action(request(0, state=XingqiuState(rain_swords=4)))
    state = XingqiuState(rain_swords=2, stance_active=True, wave_index=3, pending_heals=1)
    assert XingqiuState.model_validate_json(state.model_dump_json()) == state


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps):
    r = BattleRequest(party=[PartyMember(character=load_character('xingqiu'), constellation=cons),
                             PartyMember(character=load_character('skirk'))],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


from coordinated_helpers import expected_triggers, foreground_spans, start_delay

RAIN = '古华剑·裁雨留虹 · 剑雨伤害'


def test_battle_sword_rain_on_normal_start_with_gate():
    out = battle(0, [act('burst'), Swap(actor='skirk'), *[act('normal') for _ in range(4)], Wait(frames=60)])
    assert out.completed, out.error
    normals = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'].startswith('normal_attack')
               and e.actor == 10000114]
    rain = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == RAIN]
    delay = start_delay('skirk', 'xingqiu')
    triggers = expected_triggers(foreground_spans(out), active_from=normals[0], delay=delay)
    # 普攻开始（再过丝柯克的起手延迟 12 帧，gcsim）触发并限频 60 帧；持续普攻期间每 60 帧再召唤一波。
    assert delay == 12 and triggers[0] == normals[0] + delay and any(f - delay not in normals for f in triggers)
    sizes = [2, 3, 2, 3, 2, 3]
    assert rain == [f + 20 for f, n in zip(triggers, sizes) for _ in range(n)]


def test_battle_stance_lasts_33_frames_past_its_duration():
    """gcsim：虹剑势状态为持续时间 + 33 帧施放动画（15 秒 = 900 帧 → 第 933 帧结束），之前开始的普攻仍召唤剑雨。"""
    def rain_after(wait):
        out = battle(0, [act('burst'), Swap(actor='skirk'), Wait(frames=wait), act('normal'), Wait(frames=60)])
        assert out.completed, out.error
        start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.actor == 10000114
                     and e.details['action'].startswith('normal_attack'))
        return start, [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == RAIN]
    delay = start_delay('skirk', 'xingqiu')
    inside, rain = rain_after(860)
    assert 900 < inside + delay < 933 and rain
    outside, rain = rain_after(910)
    assert outside + delay >= 933 and not rain


def test_battle_rain_screen_expiry_heals_and_shatter():
    out = battle(1, [act('skill'), Swap(actor='skirk'), act('normal', incoming_damage=500), Wait(frames=1000)])
    assert out.completed, out.error
    skill_start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill')
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'xingqiu.rain_screen']
    assert expiry == [skill_start + 900]
    heals = [e.frame for e in out.logs if e.kind == 'healing']
    # 受击破碎一柄立即治疗一次；到期时剩余三柄（一命共四柄）各治疗一次。
    assert len(heals) == 4 and heals.count(expiry[0]) == 3
    damage = next(e for e in out.logs if e.kind == 'health' and e.details['reason'] == 'damage')
    assert damage.details['theoretical'] < 500
    assert out.final_state['characters'][str(ID)]['rain_swords'] == 0


def test_battle_sword_rain_ticker_stops_outside_normal_attacks():
    out = battle(0, [act('burst'), Swap(actor='skirk'), act('normal'), act('normal'), act('dash'), Wait(frames=180)])
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'normal_attack_1')
    dash = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'dash')
    waves = sorted({e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == RAIN})
    # 冲刺打断普攻状态后不再召唤；等待期间同样不召唤。
    assert waves and waves[0] == start + start_delay('skirk', 'xingqiu') + 20 and all(f - 20 < dash for f in waves)


def rain_triggers(out):
    return sorted({e.frame - 20 for e in out.logs if e.kind == 'damage' and e.details['skill'] == RAIN})


def test_battle_sword_rain_ticker_stops_during_swap():
    out = battle(0, [act('burst'), Swap(actor='skirk'), act('normal'), act('normal'), act('normal'),
                     Swap(actor=ID), Wait(frames=100)])
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'normal_attack_1')
    back = [e.frame for e in out.logs if e.kind == 'swap'][-1]
    first = start + start_delay('skirk', 'xingqiu')
    # 第一波后 60 帧的复查落在切回行秋的切人耗时内（gcsim 的切人状态），不再召唤。
    assert back - 12 < first + 60 <= back
    assert rain_triggers(out) == [first]


def test_battle_sword_rain_ticker_yields_to_delayed_n1_start():
    out = battle(0, [act('burst'), Swap(actor='skirk'), *[act('normal') for _ in range(3)], act('dash'),
                     act('normal'), act('normal'), Wait(frames=60)])
    assert out.completed, out.error
    n1 = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'normal_attack_1']
    delay = start_delay('skirk', 'xingqiu')
    first = n1[0] + delay
    # 冲刺后新一轮一段普攻开始不足起手延迟时，复查跳过并停止（gcsim shouldDelay：NormalCounter == 1），
    # 由延迟后的一段普攻起手检查召唤。
    assert n1[1] <= first + 60 < n1[1] + delay
    assert rain_triggers(out)[:2] == [first, n1[1] + delay]


# ---- 雨帘剑环绕：按帧战斗中 0 伤害的水元素命中 --------------------------------------------------

def orbital_frames(out):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == '雨帘剑环绕'
            and e.actor == 10000025]


def test_orbital_component_is_zero_damage_hydro_without_attack_type():
    skill = x.damage('orbital')
    assert skill.multiplier == 0 and skill.element == Element.HYDRO and skill.damage_type is None


def test_battle_orbital_applies_hydro_on_gcsim_schedule():
    out = battle(0, [act('skill'), Wait(frames=200), act('burst'), Wait(frames=1200)])
    assert out.completed, out.error
    frames = orbital_frames(out)
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    # 战技后 44 帧首次，之后每 135 帧；爆发只重新设定结束时间（施放后 15 秒），不重新起算。
    assert frames[:3] == [44, 179, 314]
    assert all(b - a == 135 for a, b in zip(frames, frames[1:]))
    assert frames[-1] < burst + 15 * 60 <= frames[-1] + 135
    # gcsim 中为 0 伤害的攻击：每次都附着水元素（无附着冷却）。
    hits = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '雨帘剑环绕']
    assert all(e.details['amount'] == 0 for e in hits)
    assert [e.frame for e in out.logs if e.kind == 'aura' and e.details['element'] == 'hydro'
            and e.actor == 10000025 and e.frame in frames] == frames
    assert any('Rain Screen orbital' in a for a in out.assumptions)


def test_battle_orbital_starts_after_burst_and_reacts():
    out = battle(0, [act('burst'), Wait(frames=60)])
    assert out.completed, out.error
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    assert orbital_frames(out)[0] == burst + 19
    # 冰元素附着上的环绕水元素触发冻结（爆发本身无水元素命中），来源记为行秋。
    r = BattleRequest(party=[PartyMember(character=load_character('xingqiu')), PartyMember(character=load_character('shenhe'))],
                      rotations=[Rotation(steps=[Swap(actor='shenhe'), act('skill'), Swap(actor='xingqiu'),
                                                 act('burst'), Wait(frames=60)])], log_mode='full')
    out = simulate_battle(r)
    assert out.completed, out.error
    assert any(e.kind == 'reaction' and e.details['reaction'] == 'freeze' and e.actor == 10000025
               and e.frame in orbital_frames(out) for e in out.logs)
