"""八重神子：固定数据、杀生樱与位阶、天狐显真与霆雷、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.yaemiko import actions as ym
from gi_simulator.skills.yaemiko import mechanics
from gi_simulator.skills.yaemiko.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.yaemiko.validation import validate_data

ID = 10000058
FIXTURES = Path(__file__).with_name('fixtures') / 'yaemiko'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['yaemiko']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0):
    return ActionRequest(action=ym.cast('skill'), party=[
        PartyMember(character=load_character('yaemiko'), constellation=cons),
        PartyMember(character=load_character('fischl'))])


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def ratio(result, index=0):
    b = result.damages[index].breakdown
    return b.skill_multiplier * b.talent_multiplier


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('yaemiko')
    assert registration.energy_max == 90 and registration.constellation_id == 5801
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ym.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/yaemiko.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('60%', '45%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_sakura_levels_and_replacement():
    r, first = step(request(), ym.cast('skill'))
    assert state(r).sakura == [0] and first.periodic_effects[0].effect_id == 'yaemiko.sakura_0'
    # 落雷位阶等于存在的杀生樱数量。
    _, tick = step(r, ym.cast('sakura_tick'))
    assert ratio(tick) == pytest.approx(param('combat2', 'param1'))
    r, _ = step(r, ym.cast('skill'))
    r, _ = step(r, ym.cast('skill'))
    _, tick = step(r, ym.cast('sakura_tick'))
    assert ratio(tick) == pytest.approx(param('combat2', 'param3'))
    # 第四株摧毁最早的一株，复用其槽位。
    r, fourth = step(r, ym.cast('skill'))
    assert state(r).sakura == [1, 2, 0] and fourth.periodic_effects[0].effect_id == 'yaemiko.sakura_0'
    r = mechanics.expire_yaemiko(r, 1)
    assert state(r).sakura == [2, 0]
    # 二命：初始贰阶，上限肆阶。
    c2, _ = step(request(2), ym.cast('skill'))
    _, tick = step(c2, ym.cast('sakura_tick'))
    assert ratio(tick) == pytest.approx(param('combat2', 'param2'))
    for _ in range(2):
        c2, _ = step(c2, ym.cast('skill'))
    _, tick = step(c2, ym.cast('sakura_tick'))
    assert ratio(tick) == pytest.approx(param('combat2', 'param4'))


def test_burst_destroys_sakura():
    r = request()
    for _ in range(2):
        r, _ = step(r, ym.cast('skill'))
    r, burst = step(r, ym.cast('burst'))
    assert len(burst.damages) == 3 and state(r).sakura == [] and state(r).thunderbolts == 2
    assert ratio(burst, 1) == pytest.approx(param('combat3', 'param2'))
    with pytest.raises(ValueError, match='without any Sakura'):
        step(r, ym.cast('sakura_tick'))


def test_a4_c1_c4_c6():
    a4 = [b for b in collect_character_buffs(request(), 0) if b.name == '启蜇之祝词']
    assert a4[0].damage_types == ['skill'] and a4[0].conversions[0].ratio == pytest.approx(.0015)
    r, _ = step(request(6), ym.cast('skill'))
    r, tick = step(r, ym.cast('sakura_tick'))
    names = {u.name for u in tick.damages[0].buff_usages}
    assert '大杀生咒禁' in names
    # 四命：落雷命中给全队雷元素伤害加成。
    assert {e.target_index for e in tick.applied_effects if e.effect_id == 'yaemiko.c4'} == {0, 1}
    assert tick.applied_effects[0].buff.elemental_damage_bonus == {Element.ELECTRO: pytest.approx(.2)}
    r, burst = step(r, ym.cast('burst'))
    assert [(e.kind, e.amount) for e in burst.energy_events] == [('direct_energy', 8)]


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, cons=0):
    party = [PartyMember(character=load_character('yaemiko'), constellation=cons),
             PartyMember(character=load_character('fischl'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected', equipment_states={'yaemiko': {'energy': 90}}))
    assert out.completed, out.error
    return out


def hits(out, action):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == action]


def test_battle_sakura_cadence_and_expiry():
    out = battle([ActionCommand(action='skill'), Wait(frames=1000)])
    # 施放后 120 帧首次落雷、每 176 帧一次，落雷 1 帧后命中；14 秒（加出现前的 34 帧）后消失，共 5 次。
    assert hits(out, 'sakura_tick') == [121 + 176 * k for k in range(5)]
    assert out.final_state['characters'][str(ID)]['sakura'] == []


def test_battle_three_charges_burst_and_a1_reset():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='skill'), ActionCommand(action='skill'),
                  Wait(frames=60), ActionCommand(action='burst'), ActionCommand(action='skill'),
                  ActionCommand(action='skill'), ActionCommand(action='skill'), Wait(frames=30)])
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    assert hits(out, 'burst') == [burst + 100, burst + 154, burst + 178, burst + 202]
    # 突破一：摧毁三株重置三次战技冷却，爆发后可以立刻再施放三次。
    skills = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill']
    assert len(skills) == 6 and skills[3] == burst + 113
    ticks = hits(out, 'sakura_tick')
    assert all(not (burst <= f < skills[3] + 120) for f in ticks)  # 摧毁后不再落雷
