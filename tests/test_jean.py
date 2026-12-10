"""琴：固定数据、风压剑与长按、蒲公英之风与领域、突破天赋、命座与按帧战斗（含自身扩散）。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.battle.aura import swirl_attack_units
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.jean import actions as j
from gi_simulator.skills.jean.definition import DEFINITION, MECHANISMS, FIELD_TICKS
from gi_simulator.skills.jean.mechanics import expire_jean, enter_frames, hold_frames
from gi_simulator.skills.jean.models import JeanHitInputs, JeanState
from gi_simulator.skills.jean.validation import validate_data

ID = 10000003
MAIN = dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery')
FIXTURES = Path(__file__).with_name('fixtures') / 'jean'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['jean']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, team=('xingqiu', 'bennett', 'xiangling')):
    level = {6: 90, 4: 70, 3: 60, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=j.cast_skill(), party=[
        PartyMember(character=load_character('jean', level=level, ascension=ascension), constellation=cons),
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
    registration = character_registration('jean')
    assert registration.energy_max == 80 and registration.constellation_id == 301
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    skill = j.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.ANEMO if combat != 'combat1' else Element.NONE)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/jean.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('3次攻击', '4次攻击')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_action_parameters():
    assert hold_frames({}) == 0 and hold_frames({'hold': 500}) == 300
    assert enter_frames({}) == [40] and enter_frames({'enter': 3}) == [40, 240, 440]
    assert enter_frames({'enter': 2, 'enter_delay': 30}) == [40, 70]
    with pytest.raises(ValueError):
        hold_frames({'hold': -1})
    with pytest.raises(ValueError):
        enter_frames({'delay': 3})


# ---- 战技与爆发 ---------------------------------------------------------------------------

def test_skill_and_c1_hold():
    _, tap = step(request(1), j.cast_skill())
    _, short = step(request(1), j.cast_skill(hold=59))
    _, held = step(request(1), j.cast_skill(hold=60))
    _, c0 = step(request(0), j.cast_skill(hold=60))
    assert tap.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    assert short.damages[0].expected == pytest.approx(tap.damages[0].expected)
    assert c0.damages[0].expected == pytest.approx(tap.damages[0].expected)
    # 一命 +40% 伤害加成（与其他增伤相加）。
    assert (held.damages[0].breakdown.damage_bonus_multiplier
            - tap.damages[0].breakdown.damage_bonus_multiplier) == pytest.approx(.4)
    with pytest.raises(ValueError, match='skill\\[hold=N\\]'):
        step(request(), DEFINITION.action('skill_hold'))


def test_skill_level_uses_c5_and_burst_c3():
    _, skill = step(request(5), j.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', 13))
    _, burst = step(request(3), j.cast_burst())
    assert burst.damages[1].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13))


def test_burst_enters_field_a4_and_c4():
    r, result = step(request(4), j.cast_burst(enter=3))
    multipliers = [d.breakdown.skill_multiplier for d in result.damages]
    enter, burst = param('combat3', 'param2', 13), param('combat3', 'param1', 13)   # 三命
    assert multipliers == [pytest.approx(v) for v in (enter, burst, enter, enter)]
    assert state(r).field_active and state(r).field_ticks == 0
    assert result.periodic_effects[0].effect_id == 'jean.field' and result.periodic_effects[0].snapshot
    assert [(e.amount, e.target_id) for e in result.energy_events] == [(16, ID)]
    shred = [e for e in result.applied_effects if e.effect_id == 'jean.c4']
    assert shred and shred[0].buff.elemental_resistance_shred == {Element.ANEMO: .4}
    _, low = step(request(0, ascension=3), j.cast_burst())
    assert not low.energy_events and not [e for e in low.applied_effects if e.effect_id == 'jean.c4']


def test_field_ticks_heal_and_exit():
    r, _ = step(request(), j.cast_burst())
    attack = resolve_member_stats(r, 0)['attack']
    bonus = resolve_member_stats(r, 0).get('healing_bonus', 0)
    r, first = step(r, j.cast_field_tick())
    assert len(first.healings) == 4 and not first.damages
    expected = (param('combat3', 'param3') * attack + param('combat3', 'param4')) * (1 + bonus)
    assert first.healings[0].healing.amount == pytest.approx(expected)
    for n in range(1, FIELD_TICKS + 1):
        r, tick = step(r, j.cast_field_tick())
        assert [h.target_index for h in tick.healings] == [0]
        assert tick.healings[0].healing.amount == pytest.approx(
            (param('combat3', 'param5') * attack + param('combat3', 'param6')) * (1 + bonus))
        assert len(tick.damages) == (1 if n == FIELD_TICKS else 0)
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    with pytest.raises(ValueError):
        step(r, j.cast_field_tick())
    expired = expire_jean(r, 'field')
    assert not state(expired).field_active


def test_a1_heal_requires_confirmed_roll():
    def normal(r, inputs):
        contexts = [HitContext(character_inputs={ID: inputs})] if inputs is not None else None
        return step(r, j.cast_normal_attack(1), hit_contexts=contexts)[1]
    r = request()
    attack = resolve_member_stats(r, 0)['attack']
    healed = normal(r, JeanHitInputs(a1_heal=True))
    assert len(healed.healings) == 4
    assert healed.healings[0].healing.multiplier == pytest.approx(.15)
    assert healed.healings[0].healing.scaling_stat_value == pytest.approx(attack)
    assert not normal(r, JeanHitInputs(a1_heal=False)).healings and not normal(r, None).healings
    assert not normal(request(ascension=0), JeanHitInputs(a1_heal=True)).healings
    # 重击不触发。
    assert not step(r, j.cast_charged_attack(), hit_contexts=[HitContext(
        character_inputs={ID: JeanHitInputs(a1_heal=True)})])[1].healings


def test_c6_damage_reduction():
    r, _ = step(request(6), j.cast_burst())
    _, hit = step(r, j.cast_normal_attack(1), incoming_damage=1000)
    assert hit.incoming_damage_multiplier == pytest.approx(.65)
    r = expire_jean(r, 'field')
    assert state(r).c6_hits == 3
    for remaining in (2, 1, 0):
        r, hit = step(r, j.cast_normal_attack(1), incoming_damage=1000)
        assert hit.incoming_damage_multiplier == pytest.approx(.65) and state(r).c6_hits == remaining
    _, hit = step(r, j.cast_normal_attack(1), incoming_damage=1000)
    assert hit.incoming_damage_multiplier == 1
    assert state(expire_jean(expire_jean(step(request(6), j.cast_burst())[0], 'field'), 'c6')).c6_hits == 0
    r, _ = step(request(5), j.cast_burst())
    assert step(r, j.cast_normal_attack(1), incoming_damage=1000)[1].incoming_damage_multiplier == 1


def test_state_roundtrip():
    st = JeanState(field_active=True, field_level=12, field_ticks=4, skill_c1=True, c6_hits=2)
    assert JeanState.model_validate_json(st.model_dump_json()) == st


# ---- 自身扩散（通用） ---------------------------------------------------------------------

def test_swirl_attack_units():
    # gcsim calcSwirlAtkDurability：消耗的风元素量不少于攻击量时为 1.25 × (25 - 1) + 25 = 55 点耐久。
    assert swirl_attack_units(1, 1) == pytest.approx(55 / 25)
    assert swirl_attack_units(.5, 1) == pytest.approx((1.25 * (6.25 - 1) + 25) / 25)


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, team=('xingqiu', 'bennett'), seed=None, jean_sets=None):
    from gi_simulator import artifacts_from_stats
    artifacts = None if jean_sets is None else artifacts_from_stats(
        main_stats=MAIN, substats={}, sets=jean_sets)
    r = BattleRequest(party=[PartyMember(character=load_character('jean'), constellation=cons, artifacts=artifacts),
                             *(PartyMember(character=load_character(k)) for k in team)],
                      rotations=[Rotation(steps=steps)], log_mode='full', equipment_states={'jean': {'energy': 80}},
                      **({'seed': seed} if seed is not None else {}))
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damages(out, name=''):
    return [e for e in out.logs if e.kind == 'damage' and name in (e.details.get('skill') or '')]


def start_of(out, action):
    return next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == action)


def test_battle_burst_field_timeline():
    out = battle(0, [act('burst'), Wait(frames=700)])
    assert out.completed, out.error
    start = start_of(out, 'burst')
    assert [e.frame - start for e in damages(out, '出入领域')] == [40, 640]
    assert [e.frame - start for e in damages(out, '爆发伤害')] == [55]
    heals = [e for e in out.logs if e.kind == 'healing' and e.actor == ID]
    frames = sorted({e.frame - start for e in heals})
    assert frames == [40 + 60 * n for n in range(FIELD_TICKS + 1)]
    assert sum(e.frame - start == 40 for e in heals) == 3     # 展开时全队
    assert out.final_state['equipment'][str(ID)]['energy'] == pytest.approx(16)
    assert not out.final_state['characters'][str(ID)]['field_active']


def test_battle_burst_enter_param_and_hold_skill():
    out = battle(0, [act('skill[hold=60]'), act('burst[enter=2]'), Wait(frames=700)])
    assert out.completed, out.error
    skill = start_of(out, 'skill')
    assert [e.frame - skill for e in damages(out, '风压剑')] == [81]
    burst = start_of(out, 'burst')
    assert [e.frame - burst for e in damages(out, '出入领域')] == [40, 340, 640]
    assert burst - skill == 46 + 60   # 长按推迟动作时长
    spawned = sum(e.details.get('count', 0) for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID)
    assert spawned in (2, 3)
    bad = battle(0, [act('skill[enter=2]')])
    assert not bad.completed and 'parameters' in bad.error


def test_battle_self_swirl_with_inspiration_field():
    # 班尼特领域给当前场上角色附着火元素；琴领域的每次持续治疗判定扩散它，5 帧后对敌人造成火元素扩散并附着。
    steps = [Swap(actor='bennett'), act('burst'), Swap(actor='jean'), act('burst'), Wait(frames=200)]
    out = battle(0, steps, jean_sets={'viridescentvenerer': 4})
    assert out.completed, out.error
    start = [e.frame for e in out.logs if e.kind == 'action_start'
             and e.actor == ID and e.details['action'] == 'burst'][0]
    swirls = [e for e in out.logs if e.kind == 'self_swirl']
    assert swirls and swirls[0].frame == start + 100 and swirls[0].details['element'] == 'pyro'
    hits = [e for e in damages(out, 'swirl') if e.frame == start + 105]
    assert hits and hits[0].details['element'] == 'pyro'
    # 翠绿之影：扩散伤害命中敌人也降低火元素抗性。
    assert any(e.kind == 'buff' and 'viridescent.pyro' in str(e.details.get('effect')) for e in out.logs
               if e.frame == start + 105)
    # 没有自身元素时不扩散。
    plain = battle(0, [act('burst'), Wait(frames=200)])
    assert not [e for e in plain.logs if e.kind == 'self_swirl']


def test_battle_burst_snapshots_at_cast_before_field():
    # 爆发在施放时（第 0 帧）锁面板，第 40 帧才展开领域（gcsim 同一份 snap）：切人后立即施放时，
    # 班尼特领域在这 40 帧内才作用到琴，伤害、领域治疗与离开领域伤害都不含它。
    def burst(steps):
        out = battle(0, steps + [act('burst'), Wait(frames=700)])
        assert out.completed, out.error
        start = [e.frame for e in out.logs if e.kind == 'action_start'
                 and e.actor == ID and e.details['action'] == 'burst'][-1]
        hits = [round(e.details['amount'], 4) for e in out.logs if e.kind == 'damage' and e.actor == ID
                and e.frame >= start and 'swirl' not in e.details['skill']]
        heals = [round(e.details['amount'], 4) for e in out.logs if e.kind == 'healing' and e.actor == ID
                 and e.frame >= start]
        return out, start, hits, heals
    out, start, hits, heals = burst([Swap(actor='bennett'), act('burst'), Swap(actor='jean')])
    snaps = [e for e in out.logs if e.kind == 'stat_snapshot' and e.actor == ID and e.frame >= start]
    assert snaps and snaps[0].frame == start and snaps[0].details.get('action') == 'burst'
    assert any(e.kind == 'buff' and e.frame in range(start + 1, start + 40) and 'bennett' in str(e.details)
               for e in out.logs), '班尼特领域应在施放后 40 帧内作用到琴'
    _, _, plain_hits, plain_heals = burst([])
    assert len(hits) == 3 and hits == plain_hits
    assert heals == plain_heals


def test_battle_a1_heals_and_c2_attack_speed():
    out = battle(0, [act('normal')] * 5 + [Wait(frames=60)], seed=3)
    assert out.completed, out.error
    heals = {e.frame for e in out.logs if e.kind == 'healing' and e.actor == ID}
    assert 0 < len(heals) < 5
    # 二命：琴在场上拾取微粒后全队普攻攻速 +15%，普攻衔接缩短。
    def normals(cons):
        out = battle(cons, [act('skill'), Wait(frames=150), act('normal'), act('normal'), Wait(frames=60)])
        assert out.completed, out.error
        frames = [e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ID
                  and e.details['action'].startswith('normal_attack')]
        return frames[1] - frames[0]
    assert normals(0) == 22 and normals(2) == 22 - int(22 * .125)
