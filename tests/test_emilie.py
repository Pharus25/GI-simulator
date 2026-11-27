"""艾梅莉埃：固定数据、柔灯之匣的品阶与香韵、三阶与放回、突破天赋、命座与按帧战斗（对照 gcsim）。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects, HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.emilie import actions as emilie
from gi_simulator.skills.emilie import mechanics
from gi_simulator.skills.emilie.definition import DEFINITION, MECHANISMS, random_drop_hit_chance
from gi_simulator.skills.emilie.models import EmilieHitInputs, EmilieInputs, EmilieState
from gi_simulator.skills.emilie.validation import validate_data

ID = 10000099
BENNETT = 10000032
FIXTURES = Path(__file__).with_name('fixtures') / 'emilie'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['emilie']
TEAM = ('emilie', 'bennett', 'xilonen', 'kinich')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def party(cons=0, ascension=6):
    members = []
    for key in TEAM:
        character = load_character(key)
        if key == 'emilie':
            character = character.model_copy(update={'ascension': ascension})
        members.append(PartyMember(character=character, constellation=cons if key == 'emilie' else 0))
    return members


def request(cons=0, ascension=6, **state):
    r = ActionRequest(action=emilie.cast_skill(), party=party(cons, ascension))
    r.character_states[ID] = EmilieState(**state)
    return r


def step(r, action, caster=0, inputs=None, contexts=None):
    update = {'action': action, 'caster_index': caster, 'active_index': caster, 'hit': True}
    if inputs is not None:
        update['character_inputs'] = {ID: inputs}
    if contexts is not None:
        update['hit_contexts'] = contexts
    r = r.model_copy(deep=True, update=update)
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def buffs(damage):
    return {u.name: u.values for u in damage.buff_usages}


def element(r, key):
    raw = r.model_copy(deep=True, update={'action': emilie.action(key)})
    (skill,) = mechanics.build_effects(raw).damages
    return skill.element.name


def attack(r):
    return resolve_member_stats(r, 0)['attack']


# ---- 数据 ------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('emilie')
    assert registration.energy_max == 50 and registration.constellation_id == 9901
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert emilie.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_component_types():
    cleardew = emilie.damage('cleardew')
    assert cleardew.multiplier == pytest.approx(6) and cleardew.damage_type is None  # 不视为元素战技伤害
    assert {emilie.damage(k).damage_type for k in ('skill', 'case_level1', 'case_level2', 'spiritbreath')} == {'skill'}
    assert emilie.damage('case_level3').damage_type == 'burst'


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/emilie.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('36%', '40%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_random_drop_chance_matches_collision_area():
    # 敌人距三阶中心 0.3 米，碰撞半径 2.5 + 2 = 4.5，圆环 0.5～12 米。
    assert random_drop_hit_chance() == pytest.approx((4.5 ** 2 - .5 ** 2) / (12 ** 2 - .5 ** 2))
    assert random_drop_hit_chance(offset=10, reach=1) == pytest.approx(1 / (12 ** 2 - .5 ** 2))


# ---- 柔灯之匣 --------------------------------------------------------------------------------

def test_skill_creates_level_one_case_and_resets_scents():
    r, result = step(request(case_level=2, scents=1), emilie.cast_skill())
    (hit,) = result.damages
    assert hit.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    assert state(r).case_level == 1 and state(r).scents == 0
    r, _ = step(request(case_level=3, stored_level=2, scents=1), emilie.cast_skill())
    assert (state(r).case_level, state(r).stored_level, state(r).scents) == (3, 2, 1)  # 三阶期间不创造


def test_case_attacks_and_scent_collection():
    _, one = step(request(case_level=1), emilie.action('case_attack'))
    _, two = step(request(case_level=2), emilie.action('case_attack_2'))
    assert [d.breakdown.skill_multiplier for d in one.damages] == pytest.approx([param('combat2', 'param2')])
    assert [d.breakdown.skill_multiplier for d in two.damages] == pytest.approx([param('combat2', 'param3')] * 2)
    member = party()[0]
    s = EmilieState(case_level=1, scents=1)
    assert not mechanics.collect_scents(s, member) and s.case_level == 1
    mechanics.generate_scent(s, 'test')
    assert not mechanics.collect_scents(s, member) and (s.case_level, s.scents) == (2, 0)
    s.scents = 3
    assert mechanics.collect_scents(s, member) and (s.case_level, s.scents) == (2, 1)  # 突破一：清露香氛
    low = EmilieState(case_level=2, scents=2)
    assert not mechanics.collect_scents(low, party(ascension=0)[0]) and low.scents == 2
    reset = EmilieState(case_level=2, scents=1)
    assert not mechanics.collect_scents(reset, member, reset_expired=True) and (reset.case_level, reset.scents) == (1, 0)
    assert not mechanics.collect_scents(EmilieState(case_level=3, scents=5), member)


def test_cleardew_requires_ascension_one():
    _, result = step(request(), emilie.action('cleardew'))
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(6)
    with pytest.raises(ValueError, match='ascension 1'):
        step(request(ascension=0), emilie.action('cleardew'))


def test_burst_stores_and_returns_case():
    r, result = step(request(case_level=2, scents=1), emilie.cast_burst())
    assert not result.damages and (state(r).case_level, state(r).stored_level, state(r).scents) == (3, 2, 1)
    _, tick = step(r, emilie.action('case_attack_3'))
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    mechanics.end_burst_case(state(r))
    assert state(r).case_level == 0
    assert mechanics.return_case(state(r)) == 2 and (state(r).case_level, state(r).stored_level) == (2, 0)
    fresh = EmilieState()
    mechanics.open_burst_case(fresh)
    assert fresh.stored_level == 0 and mechanics.return_case(fresh) == 1


# ---- 突破天赋与命座 ---------------------------------------------------------------------------

def test_a4_bonus_against_burning_targets():
    r = request()
    expected = min(attack(r) * .15 / 1000, .36)
    burning = [HitContext(character_inputs={ID: EmilieHitInputs(target_burning=True)})]
    _, result = step(r, emilie.action('case_attack'), contexts=burning)
    assert buffs(result.damages[0])['精馏'] == {'damage_bonus': pytest.approx(expected)}
    _, plain = step(r, emilie.action('case_attack'), contexts=[HitContext(enemy_auras=['pyro'])])
    assert '精馏' not in buffs(plain.damages[0])
    _, auras = step(r, emilie.action('case_attack'), contexts=[HitContext(enemy_auras=['pyro', 'dendro', 'burning'])])
    assert '精馏' in buffs(auras.damages[0])
    _, low = step(request(ascension=3), emilie.action('case_attack'), contexts=burning)
    assert '精馏' not in buffs(low.damages[0])


def test_c1_bonus_and_scents_from_burning():
    _, skill = step(request(cons=1), emilie.cast_skill())
    assert buffs(skill.damages[0])['淡香浸析'] == {'damage_bonus': pytest.approx(.2)}
    _, cleardew = step(request(cons=1), emilie.action('cleardew'))
    assert '淡香浸析' in buffs(cleardew.damages[0])
    _, burst = step(request(cons=1, case_level=3), emilie.action('case_attack_3'))
    assert '淡香浸析' not in buffs(burst.damages[0])
    r = request(cons=1, case_level=1)
    effects = ActionEffects()
    event = ReactionEvent(source_id=BENNETT, reaction=Reaction.BURNING, elements=['pyro', 'dendro'])
    mechanics.on_event(r, event, effects)
    mechanics.on_event(r, event, effects)
    assert state(r).scents == 1 and not state(r).c1_ready  # 2.9 秒一次
    assert [(e.key, e.duration) for e in effects.state_events] == [('emilie.c1', 2.9)]
    mechanics.on_event(request(case_level=1), event, effects)  # 零命无效果


def test_c2_shreds_on_skill_burst_and_cleardew_only():
    for action in (emilie.cast_skill(), emilie.action('spiritbreath'), emilie.action('cleardew')):
        _, result = step(request(cons=2), action)
        assert [e.effect_id for e in result.applied_effects] == ['emilie.c2']
        assert result.applied_effects[0].duration == 10
    _, tick = step(request(cons=2, case_level=3), emilie.action('case_attack_3'))
    assert [e.effect_id for e in tick.applied_effects] == ['emilie.c2']
    _, case = step(request(cons=2, case_level=1), emilie.action('case_attack'))
    assert not case.applied_effects  # gcsim：纯露芳息不减抗
    _, missed = step(request(cons=2), emilie.cast_skill(), contexts=[HitContext(hit=False)])
    assert not missed.applied_effects


def test_c6_trace_converts_attacks_and_generates_scents():
    r, _ = step(request(cons=6), emilie.cast_skill())
    assert state(r).trace and state(r).trace_scents == 0
    assert element(r, 'normal_attack_1') == 'DENDRO' and element(r, 'charged_attack') == 'DENDRO'
    r, normal = step(r, emilie.action('normal_attack_1'))
    (hit,) = normal.damages
    assert hit.breakdown.additive_base_damage == pytest.approx(3 * attack(r))
    assert state(r).scents == 1 and state(r).trace_scents == 1
    for _ in range(3):
        r, _ = step(r, emilie.action('charged_attack'))
    assert not state(r).trace and state(r).trace_scents == 0 and state(r).scents == 4
    assert element(r, 'normal_attack_2') == 'NONE'
    _, after = step(r, emilie.action('normal_attack_2'))
    assert not after.damages[0].breakdown.additive_base_damage
    assert element(request(cons=6, trace=True), 'low_plunge') == 'NONE'
    assert element(request(cons=5, trace=True), 'normal_attack_1') == 'NONE'
    r, _ = step(request(cons=6), emilie.cast_burst(), inputs=EmilieInputs(trace_ready=False))
    assert not state(r).trace  # 12 秒限频


def test_expiry_and_roundtrip():
    r = request(case_level=2, scents=3, c1_ready=False, trace=True, trace_scents=2)
    for key in mechanics.EXPIRY_KEYS:
        r = mechanics.expire_emilie(r, key)
    assert state(r) == EmilieState(scents=3)
    with pytest.raises(ValueError, match='Unknown'):
        mechanics.expire_emilie(r, 'missing')
    s = EmilieState(case_level=3, stored_level=2, scents=5, trace=True, trace_scents=3)
    assert EmilieState.model_validate_json(s.model_dump_json()) == s
    with pytest.raises(ValueError):
        EmilieState(trace_scents=4)


# ---- 按帧战斗 --------------------------------------------------------------------------------

def battle(steps, cons=0, seed=5):
    return simulate_battle(BattleRequest(party=party(cons), damage_mode='expected', seed=seed,
                                         rotations=[Rotation(steps=steps)]))


def damage_frames(result, action):
    return [log.frame for log in result.logs if log.kind == 'damage' and log.actor == ID
            and log.details.get('action') == action]


def misses(result):
    return [log.frame for log in result.logs if log.kind == 'miss' and log.actor == ID]


def test_battle_skill_case_rhythm_and_spiritbreath():
    result = battle([ActionCommand(action='skill'), Wait(frames=1500), ActionCommand(action='skill'), Wait(frames=100)])
    assert result.completed, result.error
    assert damage_frames(result, 'skill')[0] == 37
    assert damage_frames(result, 'spiritbreath') == [62, 1537 + 62]  # 10 秒间隔：两次战技都有
    # 第 16 帧创造，每 90 帧攻击（5 帧飞行），22 秒内 14 次；没有燃烧时停留在一阶。
    assert damage_frames(result, 'case_attack')[:14] == [16 + 90 * k + 5 for k in range(1, 15)]
    assert result.final_state['cooldowns'][f'{ID}.skill'] == 1537 + 840
    spawns = [log.frame for log in result.logs if log.kind == 'particles_spawn' and log.actor == ID]
    assert spawns and all(b - a >= 150 for a, b in zip(spawns, spawns[1:]))


def mechanism_frames(result, mechanism):
    return [log.frame for log in result.logs if log.kind == 'mechanism'
            and log.details['trace']['mechanism_id'] == f'character:emilie.{mechanism}'
            and log.details['trace']['status'] == 'triggered']


def test_battle_burning_scents_upgrade_and_cleardew():
    steps = [Swap(actor=BENNETT), ActionCommand(action='skill'), Swap(actor=ID), ActionCommand(action='skill'),
             Wait(frames=700)]
    result = simulate_battle(BattleRequest(party=party(), damage_mode='expected', seed=5, log_mode='full',
                                           rotations=[Rotation(steps=steps)]))
    assert result.completed, result.error
    spawn = mechanism_frames(result, 'skill')[0]
    # 燃烧时每 0.5 秒检查；2 秒限频在到期帧仍有效（gcsim），因此每 150 帧产生一枚香韵。
    assert mechanism_frames(result, 'scent')[:4] == [spawn + 30 + 150 * k for k in range(4)]
    assert mechanism_frames(result, 'collect') == [spawn + 180]          # 第二枚：一阶 → 二阶
    assert mechanism_frames(result, 'a1') == [spawn + 480]               # 二阶再萃集两枚：清露香氛
    assert damage_frames(result, 'cleardew') == [spawn + 480 + 18]
    level2 = damage_frames(result, 'case_attack_2')
    assert level2[:2] == [spawn + 270 + 5, spawn + 270 + 23]             # 二阶两枚纯露芳息相隔 18 帧


@pytest.mark.parametrize('cons, ticks, period', [(0, 9, 3), (4, 16, 2)])
def test_battle_burst_ticks_marks_and_return(cons, ticks, period):
    result = battle([ActionCommand(action='skill'), ActionCommand(action='burst'), Wait(frames=700)], cons=cons)
    assert result.completed, result.error
    burst = next(log.frame for log in result.logs if log.kind == 'action_start' and log.details['action'] == 'burst')
    starts = [log.frame for log in result.logs if log.kind == 'action_start' and log.details['action'] == 'case_attack_3']
    assert starts == [burst + 96 + 18 * k for k in range(1, ticks + 1)]
    # 每 period 枚中第一枚落在被选定的敌人处（必中），其余随机。
    landed = set(damage_frames(result, 'case_attack_3'))
    assert all(f + 12 in landed for f in starts[::period])
    assert all(f + 12 not in landed for f in starts if f + 12 in misses(result))
    # 放回柔灯之匣：爆发后 306 帧（四命再加 120 帧），90 帧后首次攻击。
    back = burst + 306 + (120 if cons >= 4 else 0)
    case = damage_frames(result, 'case_attack') + damage_frames(result, 'case_attack_2')
    assert min(f for f in case if f > burst + 96) == back + 90 + 5


def test_battle_c6_trace_gate_and_determinism():
    steps = [ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal'),
             Wait(frames=500), ActionCommand(action='burst'), Wait(frames=200)]
    first, second = battle(steps, cons=6, seed=9), battle(steps, cons=6, seed=9)
    assert first.completed, first.error
    traces = [log.frame for log in first.logs if log.kind == 'state' and log.details.get('key') == 'emilie.trace'
              and log.details.get('operation') == 'refresh']
    assert traces == [16]  # 爆发时仍在 12 秒限频内
    assert first.damage_by_character == second.damage_by_character
