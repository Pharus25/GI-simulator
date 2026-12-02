"""八重神子：固定数据、杀生樱与位阶、天狐显真与霆雷、突破天赋、命座、按帧战斗与启示版。"""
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


def request(cons=0, revelation=False):
    return ActionRequest(action=ym.cast('skill'), party=[
        PartyMember(character=load_character('yaemiko'), constellation=cons, revelation=revelation),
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


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.combat is not None])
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


def test_battle_fourth_sakura_replaces_oldest_when_it_appears():
    """已有 3 株时再施放：最早的一株在新杀生樱出现（第 34 帧）时才被摧毁，之前的落雷照常（gcsim）。"""
    out = battle([ActionCommand(action='skill'), ActionCommand(action='skill'), ActionCommand(action='skill'),
                  Wait(frames=150), ActionCommand(action='skill'), Wait(frames=600)])
    skills = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill']
    first_ticks = [skills[0] + 121 + 176 * k for k in range(5)]
    ticks = hits(out, 'sakura_tick')
    assert [f for f in first_ticks if f < skills[3] + 34] == [f for f in ticks if f in first_ticks]
    assert not any(f in ticks for f in first_ticks if f > skills[3] + 34)


# ---- 启示版 -------------------------------------------------------------------------------------

def superconduct(r):
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.models.events import ReactionEvent
    r = r.model_copy(deep=True)
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=10000031, reaction='superconduct', elements=['cryo', 'electro']),
                       effects)
    return r, effects


def test_revelation_requires_registration():
    with pytest.raises(ValueError, match='Revelation'):
        PartyMember(character=load_character('fischl'), revelation=True)


def test_revelation_sakura_duration_and_burst_keeps_sakura():
    r, first = step(request(revelation=True), ym.cast('skill'))
    base, _ = step(request(), ym.cast('skill'))
    assert first.periodic_effects[0].duration == pytest.approx(param('combat2', 'param5') + 10 + 34 / 60)
    r, _ = step(r, ym.cast('skill'))
    r, burst = step(r, ym.cast('burst'))
    # 天狐霆雷数量仍等于杀生樱数量，但杀生樱保留。
    assert len(burst.damages) == 3 and state(r).sakura == [0, 1] and state(r).thunderbolts == 2


def test_revelation_enhanced_tick_once_per_charge():
    r, _ = step(request(revelation=True), ym.cast('skill'))
    _, plain = step(r, ym.cast('sakura_tick'))
    r, effects = superconduct(r)
    assert state(r).charged and [(e.key, e.duration) for e in effects.state_events] == [('yaemiko.charged', 8)]
    r, enhanced = step(r, ym.cast('sakura_tick'))
    assert enhanced.damages[0].expected > plain.damages[0].expected
    assert not state(r).charged and not state(r).revelation_ready and not state(r).enhanced
    keys = [(e.key, e.operation) for e in enhanced.state_events]
    assert ('yaemiko.revelation_icd', 'refresh') in keys and ('yaemiko.charged', 'clear') in keys
    # 限频中：资格保留，落雷不强化。
    r, _ = superconduct(r)
    r, limited = step(r, ym.cast('sakura_tick'))
    assert limited.damages[0].expected == pytest.approx(plain.damages[0].expected) and state(r).charged
    # 不处于辉映·星超导时没有追加星超导伤害。
    assert not enhanced.followups


def test_revelation_stellar_followup_in_radiance():
    r, _ = step(request(revelation=True), ym.cast('skill'))
    r, _ = superconduct(r)
    state(r).radiance = 'stellar_conduct'
    r, enhanced = step(r, ym.cast('sakura_tick'))
    [followup] = enhanced.followups
    assert followup.skill.reaction_damage.value == 'stellar_conduct'
    assert followup.skill.multiplier == pytest.approx(2) and followup.skill.damage_type is None


def test_revelation_constellations():
    r, _ = step(request(6, revelation=True), ym.cast('skill'))
    buffs = {b.name: b for b in collect_character_buffs(r, 0)}
    # 二命：一株杀生樱（贰阶）时八重神子与当前场上角色元素精通 +90。
    assert buffs['望月吼哕声·启示'].elemental_mastery == 90
    assert buffs['绯樱引雷章·启示'].damage_types == ['burst'] and buffs['绯樱引雷章·启示'].damage_bonus == pytest.approx(1)
    [modifier] = buffs['大杀生咒禁·启示'].reaction_modifiers
    assert modifier.origins == {'direct'} and modifier.crit_damage == pytest.approx(2)
    assert not any(b.name == '望月吼哕声·启示' for b in collect_character_buffs(r, 1))
    # 四命：落雷命中回能，5 秒一次。
    r, tick = step(r, ym.cast('sakura_tick'))
    assert [(e.amount, e.reason) for e in tick.energy_events] == [(8, '绯樱引雷章·启示')]
    r, tick = step(r, ym.cast('sakura_tick'))
    assert not tick.energy_events
    # 一命：八重神子触发超导时全队获得雷元素伤害加成与直接星超导伤害提升。
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.models.events import ReactionEvent
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=ID, reaction='superconduct', elements=['electro', 'cryo']), effects)
    c1 = [e for e in effects.applied_effects if e.effect_id == 'yaemiko.c1_revelation']
    assert {e.target_index for e in c1} == {0, 1} and c1[0].duration == 10
    assert c1[0].buff.elemental_damage_bonus == {Element.ELECTRO: pytest.approx(.5)}
    # 原版不提供这些效果。
    base, _ = step(request(6), ym.cast('skill'))
    assert not any('启示' in b.name for b in collect_character_buffs(base, 0))


def revelation_battle(steps, cons=1):
    party = [PartyMember(character=load_character('yaemiko'), constellation=cons, revelation=True),
             PartyMember(character=load_character('fischl'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected', equipment_states={'yaemiko': {'energy': 90}}))
    assert out.completed, out.error
    return out


def test_revelation_battle_a1_strike_and_extended_sakura():
    out = revelation_battle([ActionCommand(action='skill'), ActionCommand(action='skill'),
                             ActionCommand(action='skill'), Wait(frames=150), ActionCommand(action='skill'),
                             Wait(frames=1600)])
    skills = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill']
    # 突破一：第四株杀生樱出现（第 34 帧）64 帧后额外落雷。
    assert hits(out, 'a1_strike') == [skills[3] + 34 + 64]
    # 存在时间延长 10 秒：最后一株共 8 次落雷。
    last = [f for f in hits(out, 'sakura_tick') if (f - skills[3] - 121) % 176 == 0 and f > skills[3]]
    assert len(last) == 8
