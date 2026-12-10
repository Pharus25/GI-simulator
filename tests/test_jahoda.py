"""雅珂达：固定数据、索酬的巧计（突破一 / 二命）、秘藏瓶与猫猫球、协调器的伤害与治疗、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          calculate_action, load_character, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import HealingEffect
from gi_simulator.models.health import HealthState
from gi_simulator.models.healing import Healing
from gi_simulator.skills import lunar
from gi_simulator.skills.jahoda import actions as ja
from gi_simulator.skills.jahoda import mechanics
from gi_simulator.skills.jahoda.definition import DEFINITION
from gi_simulator.skills.jahoda.models import JahodaInputs, JahodaState
from gi_simulator.skills.jahoda.validation import validate_data

ID = 10000124
FIXTURES = Path(__file__).with_name('fixtures') / 'jahoda'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['jahoda']
LEVELS = {0: 20, 1: 40, 4: 70, 6: 90}
# 两名雷元素（菲林斯、伊涅芙）与一名水元素（哥伦比娅）；四人都是月兆角色，队伍为「月兆·满辉」。
TEAM = ('flins', 'columbina', 'ineffa')


def jahoda(ascension=6):
    return load_character('jahoda', level=LEVELS[ascension], ascension=ascension)


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def party(cons=0, partners=TEAM, ascension=6, active_first=False):
    members = [PartyMember(character=load_character(p)) for p in partners]
    own = PartyMember(character=jahoda(ascension), constellation=cons)
    return [own, *members] if active_first else [*members, own]


# ---- 数据 ---------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('jahoda')
    assert registration.energy_max == 70 and registration.constellation_id == 12401
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, scaling = component.rule
    skill = DEFINITION.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level) * component.ratio)
    assert skill.scaling_stat.value == 'attack'


@pytest.mark.parametrize('kind, part, old, new', [
    ('talents', 'passive1', '原本130%的伤害', '原本140%的伤害'), ('talents', 'passive2', '高于70%', '高于60%'),
    ('talents', 'combat2', '每3.5秒', '每4秒'), ('constellations', 'c1', '50%的概率', '40%的概率'),
    ('constellations', 'c4', '回复4点', '回复5点'), ('constellations', 'c6', '暴击伤害提升40%', '暴击伤害提升30%')])
def test_validation_rejects_changed_assumptions(tmp_path, kind, part, old, new):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / f'ChineseSimplified/{kind}/jahoda.json'
    data = json.loads(path.read_text())
    assert old in data[part]['description']
    data[part]['description'] = data[part]['description'].replace(old, new)
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match=part):
        validate_data(tmp_path)


# ---- 突破一 / 二命：索酬的巧计 -------------------------------------------------------------------

def request(action=None, cons=0, partners=TEAM, ascension=6, state=None, **kwargs):
    members = party(cons, partners, ascension, active_first=True)
    return ActionRequest(action=action or ja.cast_skill(), party=members,
                         character_states={ID: state or JahodaState()}, **kwargs)


@pytest.mark.parametrize('partners, cons, expected', [
    (TEAM, 0, ('electro',)),
    (TEAM, 2, ('electro', 'hydro')),                              # 二命且满辉：再记录剩余元素中最多的一种
    (('xiangling', 'xingqiu', 'ineffa'), 2, ('pyro', 'hydro')),   # 数量相同时按火、水、雷、冰的顺序
    (('xingqiu', 'ineffa'), 0, ('hydro',)),
    (('sucrose', 'kaedeharakazuha'), 2, ()),                      # 没有火、水、雷、冰元素角色
    (('xiangling', 'bennett', 'xingqiu'), 2, ('pyro',)),          # 未满辉：二命不生效
])
def test_a1_elements(partners, cons, expected):
    r = request(cons=cons, partners=partners)
    assert mechanics.a1_elements(r, r.party[0]) == expected


def test_a1_requires_ascension_1_and_shapes_robots():
    r = request(ascension=0)
    assert mechanics.a1_elements(r, r.party[0]) == ()
    r = request()
    assert mechanics.robot_count(r, r.party[0]) == 3 and mechanics.robot_interval(r, r.party[0]) == 140
    r = request(partners=('ganyu', 'ineffa', 'citlali'))
    assert mechanics.robot_count(r, r.party[0]) == 2 and mechanics.robot_interval(r, r.party[0]) == 126


def test_jahoda_is_a_moonsign_member():
    r = request(partners=('ineffa',))
    assert lunar.moonsign_level(r) == 2
    assert ID in mechanics.moonsign_members(r)


@pytest.mark.parametrize('cons, combat, bonus', [(3, 'combat3', 3), (5, 'combat2', 3), (2, 'combat3', 0)])
def test_talent_levels(cons, combat, bonus):
    assert DEFINITION.talent_level(combat, 10, cons, 'base') == 10 + bonus


# ---- 奇策·财富分配方案（显式接口） --------------------------------------------------------------

def damages(r):
    """各段的实际倍率（计算结果）与伤害元素（动作效果）。"""
    elements = [d.element for d in mechanics.build_effects(r.model_copy(deep=True)).damages]
    return list(zip([d.breakdown.skill_multiplier for d in calculate_action(r).damages], elements))


def test_explicit_skill_unfilled_and_filled():
    assert [m for m, _ in damages(request())] == [pytest.approx(param('combat2', 'param2'))]
    assert not calculate_action(request()).character_states[ID].meowballs
    r = request(character_inputs={ID: JahodaInputs(absorb='hydro', filled=True)})
    assert [m for m, _ in damages(r)] == [pytest.approx(param('combat2', 'param3'))]
    state = calculate_action(r).character_states[ID]
    assert state.flask_element == 'hydro' and state.flask_gauge == 100 and state.meowballs
    with pytest.raises(ValueError, match='absorbed element'):
        calculate_action(request(character_inputs={ID: JahodaInputs(filled=True)}))


def test_meowballs_need_ascendant_gleam():
    r = request(partners=('xingqiu',), character_inputs={ID: JahodaInputs(absorb='hydro', filled=True)})
    assert not calculate_action(r).character_states[ID].meowballs


def test_meowball_uses_absorbed_element():
    state = JahodaState(flask_element='electro', flask_gauge=60, meowballs=True)
    (multiplier, element), = damages(request(ja.cast_background('meowball'), state=state))
    assert multiplier == pytest.approx(param('combat2', 'param5')) and element == Element.ELECTRO
    with pytest.raises(ValueError, match='absorbed'):
        calculate_action(request(ja.cast_background('meowball')))


def test_state_validation():
    with pytest.raises(ValueError, match='absorbed element'):
        calculate_action(request(state=JahodaState(flask_gauge=30)))


@pytest.mark.parametrize('cons', [0, 6])
def test_c6_crit_for_moonsign_members_on_filled_flask(cons):
    partners = ('flins', 'ineffa', 'xingqiu')  # 行秋不是月兆角色
    r = request(cons=cons, partners=partners, character_inputs={ID: JahodaInputs(absorb='hydro', filled=True)})
    result = calculate_action(r)
    targets = {e.target_index for e in result.applied_effects if e.effect_id == 'jahoda.c6'}
    assert targets == ({0, 1, 2} if cons >= 6 else set())
    if cons >= 6:
        buff = next(e.buff for e in result.applied_effects if e.effect_id == 'jahoda.c6')
        assert (buff.crit_rate, buff.crit_damage) == pytest.approx((0.05, 0.40))


# ---- 秘器·猎人的七道具（显式接口） --------------------------------------------------------------

@pytest.mark.parametrize('partners, ratio', [(TEAM, 1.0), (('xiangling', 'bennett', 'ineffa'), 1.3)])
def test_robot_damage_element_and_pyro_bonus(partners, ratio):
    (multiplier, element), = damages(request(ja.cast_background('robot_hydro'), partners=partners))
    assert multiplier == pytest.approx(param('combat3', 'param2') * ratio) and element == Element.HYDRO


def test_robot_snapshot_attack_is_flat_damage():
    r = request(ja.cast_background('robot_electro'), partners=('xiangling', 'bennett', 'ineffa'),
                character_inputs={ID: JahodaInputs(robot_attack=2000.0)})
    damage, = calculate_action(r).damages
    assert damage.breakdown.skill_multiplier == 0
    assert damage.breakdown.additive_base_damage == pytest.approx(param('combat3', 'param2') * 2000 * 1.3)


def heal_request(partners=TEAM, health=None, ascension=6):
    r = request(ja.cast_background('robot_heal'), partners=partners, ascension=ascension)
    if health is not None:
        r = r.model_copy(update={'health_states': health})
    return r


def healing_amounts(result):
    return {h.target_index: h.healing.amount for h in result.healings}


def test_robot_heal_a4_and_lowest_member_extra_heal():
    members = request().party
    full = {m.character.id: HealthState(current=1000, maximum=1000) for m in members}
    low = dict(full)
    low[members[2].character.id] = HealthState(current=300, maximum=1000)  # 哥伦比娅生命值最低
    result = calculate_action(heal_request(health=low))
    assert set(healing_amounts(result)) == {0, 2}
    a4 = [e for e in result.applied_effects if e.effect_id == 'jahoda.a4']
    assert [e.target_index for e in a4] == [0] and a4[0].buff.elemental_mastery == 100 and a4[0].duration == 6
    # 当前场上角色生命值不高于 70%：没有突破四，也没有额外治疗。
    low[ID] = HealthState(current=700, maximum=1000)
    result = calculate_action(heal_request(health=low))
    assert set(healing_amounts(result)) == {0}
    assert not [e for e in result.applied_effects if e.effect_id == 'jahoda.a4']


def test_robot_heal_hydro_a1_multiplies_healing():
    plain = calculate_action(heal_request(partners=('flins', 'ineffa')))
    hydro = calculate_action(heal_request(partners=('xingqiu', 'flins')))
    # 全员满生命值：额外治疗落在第一名角色（雅珂达自己，gcsim 同），协调器治疗当前场上角色（也是雅珂达）。
    assert [h.target_index for h in plain.healings] == [h.target_index for h in hydro.healings] == [0, 0]
    for a, b in zip(plain.healings, hydro.healings):
        assert b.healing.amount == pytest.approx(a.healing.amount * 1.2)


def test_member_healing_target_requires_index():
    healing = Healing(name='x', multiplier=10)
    with pytest.raises(ValueError, match='target_index'):
        HealingEffect(healing=healing, target='member')
    with pytest.raises(ValueError, match='target_index'):
        HealingEffect(healing=healing, target='active', target_index=1)


# ---- 按帧战斗 ----------------------------------------------------------------------------------

def battle(steps, *, cons=0, partners=TEAM, ascension=6, active_first=False):
    members = party(cons, partners, ascension, active_first)
    out = simulate_battle(BattleRequest(party=members, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected'))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=ID):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def hits(out, fragment):
    return [e for e in logs(out, 'damage') if fragment in e.details['skill']]


def test_skill_without_aura_drains_unfilled_after_pursuit():
    out = battle([act('skill'), Swap(actor='flins'), Wait(frames=60)], partners=('flins',), active_first=True)
    unfilled, = hits(out, '未装满')
    drain = 30 + 334
    assert unfilled.frame == drain + 4
    cooldown = [e for e in logs(out, 'cooldown') if e.details.get('action') == 'skill']
    assert cooldown[-1].details['ready_frame'] == drain + 930
    end = next(e for e in logs(out, 'action_end') if e.details['action'] == 'skill')
    assert end.frame == drain + 41  # 清空后按切人的衔接帧结束
    spawn, = logs(out, 'particles_spawn')
    assert spawn.details['count'] == 4 and spawn.details['element'] == 'anemo'


def test_skill_recast_drains_early():
    out = battle([act('skill'), act('skill'), Wait(frames=60)], partners=('flins',), active_first=True)
    unfilled, = hits(out, '未装满')
    assert unfilled.frame == 42 + 4
    starts = [e.details['action'] for e in logs(out, 'action_start') if not e.details.get('background')]
    assert starts == ['skill', 'skill_recast']


def hydro_steps(*after):
    return [act('skill', actor=resolve_character_id('xingqiu')), Swap(actor='jahoda'), act('skill'), *after]


def test_skill_fills_on_hydro_and_meowballs_in_gleam():
    # 行秋挂水；雅珂达第 37 帧起每 30 帧装填 20 点，满 100 点后 4 帧清空，装满伤害再 2 帧命中。
    out = battle(hydro_steps(Swap(actor='ineffa'), Wait(frames=1400)), partners=('xingqiu', 'ineffa'),
                 active_first=False)
    filled, = hits(out, '装满伤害')
    cast = next(e.frame for e in logs(out, 'action_start') if e.details['action'] == 'skill')
    drain = cast + 30 + 7 + 4 * 30 + 4
    assert filled.frame == drain + 2
    meowballs = hits(out, '猫猫球')
    assert [e.frame for e in meowballs] == [drain + 129 + 116 * i + 13 for i in range(10)]
    assert {e.details['element'] for e in meowballs} == {'hydro'}
    gains = [e for e in logs(out, 'energy') if e.details.get('reason') == '软绒绒猫猫球']
    # 3.5 秒一次：每隔一枚猫猫球回复一次。
    assert [e.frame for e in gains] == [meowballs[i].frame for i in range(0, 10, 2)]


def test_no_meowballs_without_gleam():
    out = battle(hydro_steps(Swap(actor='xingqiu'), Wait(frames=600)), partners=('xingqiu', 'bennett'))
    assert hits(out, '装满伤害') and not hits(out, '猫猫球')


def test_burst_heals_and_robots_absorb():
    steps = [act('skill', actor=resolve_character_id('xingqiu')), Swap(actor='jahoda'), act('burst'),
             Swap(actor='ineffa'), Wait(frames=900)]
    out = battle(steps, cons=4, partners=('xingqiu', 'ineffa'))
    cast = next(e.frame for e in logs(out, 'action_start') if e.details['action'] == 'burst')
    burst, = hits(out, '技能伤害')
    assert burst.frame == cast + 43
    heals = [e.frame - cast for e in logs(out, 'action_start') if e.details['action'] == 'robot_heal']
    assert heals == [12 + 87 * i for i in range(9)]
    robots = hits(out, '协调器')
    assert robots and {e.details['element'] for e in robots} <= {'hydro', 'electro'}
    c4 = [e for e in logs(out, 'energy') if e.details.get('reason') == '尘沙之上的野莓']
    # 水、雷各一名：突破一记录水元素（治疗量提升），二命（四命包含）再记录雷元素，协调器增加到三个，各吸收一次。
    assert len(c4) == 3
    first = sorted(e.frame - cast for e in robots)[:3]
    assert first == [6 + 41, 6 + 41 + 41, 6 + 41 * 3]


def test_robots_need_gleam():
    steps = [act('skill', actor=resolve_character_id('xingqiu')), Swap(actor='jahoda'), act('burst'),
             Swap(actor='xingqiu'), Wait(frames=900)]
    out = battle(steps, partners=('xingqiu', 'bennett'))
    assert not hits(out, '协调器') and logs(out, 'action_start')


def test_c1_bounce_follows_meowball_by_45_frames():
    out = battle(hydro_steps(Swap(actor='ineffa'), Wait(frames=1400)), cons=1, partners=('xingqiu', 'ineffa'))
    meowballs = [e.frame for e in hits(out, '猫猫球') if '弹跳' not in e.details['skill']]
    bounces = [e.frame for e in hits(out, '弹跳')]
    assert len(meowballs) == 10 and 0 < len(bounces) < 10
    assert set(f - 45 for f in bounces) <= set(meowballs)
