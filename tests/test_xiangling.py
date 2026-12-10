"""香菱：固定数据、锅巴、旋火轮、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.xiangling import actions as x
from gi_simulator.skills.xiangling.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.xiangling.mechanics import expire_xiangling, pick_up_chili
from gi_simulator.skills.xiangling.models import XianglingState
from gi_simulator.skills.xiangling.validation import validate_data

ID = 10000023
XQ = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'xiangling'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['xiangling']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None):
    level = {6: 90, 4: 70, 0: 20}[ascension]
    r = ActionRequest(action=x.cast_skill(), party=[
        PartyMember(character=load_character('xiangling', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('xiangling')
    assert registration.energy_max == 80 and registration.constellation_id == 2301
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [n for n, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, element, _ = DEFINITION.components[key].rule
    skill = x.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == (Element.NONE if element == 'none' else Element.PYRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/xiangling.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('40%', '50%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_normal_attack_hit_counts():
    _, n3 = step(request(), x.cast_normal_attack(3))
    _, n4 = step(request(), x.cast_normal_attack(4))
    assert [d.breakdown.skill_multiplier for d in n3.damages] == [pytest.approx(param('combat1', 'param3'))] * 2
    assert [d.breakdown.skill_multiplier for d in n4.damages] == [pytest.approx(param('combat1', 'param4'))] * 4


def test_guoba_period_tick_and_c1():
    r, skill = step(request(1), x.cast_skill())
    assert not skill.damages
    period = skill.periodic_effects[0]
    assert period.effect_id == 'xiangling.guoba' and period.snapshot
    r, tick = step(r, x.cast_guoba_tick())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    c1 = [e for e in tick.applied_effects if e.effect_id == 'xiangling.c1']
    assert c1 and c1[0].target == 'enemy' and c1[0].buff.elemental_resistance_shred[Element.PYRO] == pytest.approx(0.15)
    _, no_c1 = step(step(request(0), x.cast_skill())[0], x.cast_guoba_tick())
    assert not no_c1.applied_effects
    with pytest.raises(ValueError, match='Guoba'):
        step(request(), x.cast_guoba_tick())


def test_chili_pickup_requires_a4_and_switch():
    r, _ = step(request(), x.cast_skill())
    effects = pick_up_chili(r, 1)
    assert not r.character_states[ID].guoba_active
    chili = effects.applied_effects[0]
    assert chili.target_index == 1 and chili.duration == 10 and chili.buff.attack_percent == pytest.approx(0.1)
    assert not pick_up_chili(step(request(ascension=0), x.cast_skill())[0]).applied_effects
    off = request(state=XianglingState(chili_pickup=False))
    assert not pick_up_chili(step(off, x.cast_skill())[0]).applied_effects


def test_burst_swings_pyronado_c4_c6():
    r, burst = step(request(), x.cast_burst())
    assert [d.breakdown.skill_multiplier for d in burst.damages] == [
        pytest.approx(param('combat3', n)) for n in ('param1', 'param2', 'param3')]
    period = burst.periodic_effects[0]
    assert period.effect_id == 'xiangling.pyronado' and period.duration == 10 and period.snapshot
    _, tick = step(r, x.cast_pyronado_tick())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param4'))
    with pytest.raises(ValueError, match='Pyronado'):
        step(expire_xiangling(r, 'pyronado'), x.cast_pyronado_tick())
    r6, c6 = step(request(6), x.cast_burst())
    assert c6.periodic_effects[0].duration == pytest.approx(14)
    # 六命加成在旋火轮第一次伤害时开始（gcsim 同），之后的伤害不再重复施加。
    assert not [e for e in c6.applied_effects if e.effect_id == 'xiangling.c6']
    r6, first = step(r6, x.cast_pyronado_tick())
    bonus = [e for e in first.applied_effects if e.effect_id == 'xiangling.c6']
    assert {e.target_index for e in bonus} == {0, 1} and bonus[0].duration == pytest.approx(14)
    _, second = step(r6, x.cast_pyronado_tick())
    assert not [e for e in second.applied_effects if e.effect_id == 'xiangling.c6']


def test_c2_implosion_once_until_it_explodes():
    r, n5 = step(request(2), x.cast_normal_attack(5))
    assert [f.skill.name for f in n5.followups] == ['大火宽油']
    assert n5.followups[0].skill.multiplier == pytest.approx(0.75)
    _, again = step(r, x.cast_normal_attack(5))
    assert not again.followups
    _, after = step(expire_xiangling(r, 'implosion'), x.cast_normal_attack(5))
    assert len(after.followups) == 1
    _, n4 = step(request(2), x.cast_normal_attack(4))
    assert not n4.followups


# ---- 按帧战斗 -------------------------------------------------------------------------------------

def battle(cons, steps, seed=0):
    r = BattleRequest(party=[PartyMember(character=load_character('xiangling'), constellation=cons),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', seed=seed,
                      equipment_states={ID: {'energy': 80}})
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def hits(out, name):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == name]


def test_battle_guoba_four_breaths_particles_and_chili():
    out = battle(0, [act('skill'), Swap(actor='xingqiu'), Wait(frames=460), act('normal')])
    assert out.completed, out.error
    # 锅巴在第 451 帧消失，当前场上的行秋拾取辣椒。
    late = [e for e in out.logs if e.kind == 'damage' and e.frame > 451]
    assert any(u['name'] == '绝云朝天椒' and u['recipient_id'] == XQ for u in late[0].details['buff_usages'])
    assert hits(out, '锅巴出击 · 喷火伤害') == [126, 226, 326, 426]
    assert [e.frame for e in out.logs if e.kind == 'particles_spawn'] == [126, 226, 326, 426]
    stats = [e for e in out.logs if e.kind == 'stat_snapshot']
    assert [e.frame for e in stats] == [13]
    effects = out.final_state['characters'][str(ID)]
    assert not effects['guoba_active']


def test_battle_pyronado_ticks():
    out = battle(0, [act('burst'), Wait(frames=700)])
    assert out.completed, out.error
    assert hits(out, '旋火轮 · 旋火轮伤害') == [56 + 73 * i for i in range(9)]
    c4 = battle(4, [act('burst'), Wait(frames=900)])
    assert hits(c4, '旋火轮 · 旋火轮伤害') == [56 + 73 * i for i in range(12)]


def test_battle_c2_explodes_two_seconds_later():
    out = battle(2, [act('normal')] * 5 + [Wait(frames=200)])
    assert out.completed, out.error
    n5 = hits(out, '白案功夫 · 五段伤害')
    assert hits(out, '大火宽油') == [n5[0] + 120]


def test_battle_chili_pickup_delay():
    # gcsim skill[a4_delay=N]：锅巴消失（第 451 帧）N 帧后才拾取辣椒，至多 600 帧。
    def pickups(out):
        return [e.frame for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'xiangling.a4']
    out = battle(0, [act('skill'), Wait(frames=500)])
    assert out.completed, out.error
    assert pickups(out) == [451]
    out = battle(0, [act('skill[a4_delay=90]'), Wait(frames=600)])
    assert out.completed, out.error
    assert pickups(out) == [451 + 90]
    out = battle(0, [act('skill[a4_delay=5000]'), Wait(frames=1100)])
    assert pickups(out) == [451 + 600]
