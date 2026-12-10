"""回声之林夜话：描述校验、二件套攻击力、四件套施放元素战技后的岩元素伤害加成、结晶护盾强化与到期、按帧战斗的
gcsim lastF 判定（在场拾取晶片、护盾结束 / 退场后保留 1 秒、带护盾切入）。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, ActionTiming, BattleRequest, PartyMember, PickUpCrystallize,
                          Rotation, ShieldEvent, Skill, Swap, Wait, apply_action_result, artifacts_from_stats,
                          calculate_action, load_character, record_combat_events, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.nighttimewhispersintheechoingwoods.definition import KEY, MECHANISMS, SOURCE
from gi_simulator.equipment.artifacts.nighttimewhispersintheechoingwoods.mechanics import expire_nighttime_whispers
from gi_simulator.equipment.artifacts.nighttimewhispersintheechoingwoods.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.navia import actions as navia

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='geo_damage_bonus', circlet='crit_rate')
NAVIA = 10000091
XINGQIU = 10000025


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={KEY: pieces} if pieces else {})


def party(pieces=4):
    return [PartyMember(character=load_character('navia'), artifacts=build(pieces)),
            PartyMember(character=load_character('xingqiu'))]


def request(pieces=4):
    return ActionRequest(action=navia.cast_skill(), party=party(pieces))


def state(r):
    return r.equipment_states.get(NAVIA, EquipmentState()).effect(SOURCE)


def cast(r, action, active=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active, 'hit': True})
    return apply_action_result(r, calculate_action(r))


def geo(r):
    return [b.elemental_damage_bonus[Element.GEO] for b in collect_member_buffs(r, 0) if b.name.startswith('回声之林夜话') and not b.name.endswith('件套')]


def shield():
    return ShieldEvent(source_id=XINGQIU, target_id=NAVIA, absorption=1, duration=15.1, shield_type='crystallize',
                       element='hydro')


def test_registration_description_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15034
    validate_record(read_json(f'ChineseSimplified/artifacts/{KEY}.json', FIXTURES))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_two_piece_attack_and_four_piece_window():
    two = [b for b in collect_member_buffs(request(2), 0) if b.attack_percent]
    assert any(b.attack_percent == pytest.approx(.18) for b in two)
    assert not geo(cast(request(2), navia.cast_skill()))
    r = request()
    assert not geo(r)
    r = cast(r, navia.cast_skill())
    assert state(r).active and geo(r) == [pytest.approx(.2)]
    # 装备者不在场时施放（如后台协同）不开启窗口。
    assert not geo(cast(request(), navia.cast_skill(), active=1))
    assert not geo(expire_nighttime_whispers(r, 'navia', 'window'))
    with pytest.raises(ValueError, match='four-piece'):
        expire_nighttime_whispers(r, 'xingqiu', 'window')


def test_crystallize_shield_on_field_enhances_by_150_percent():
    r = cast(request(), navia.cast_skill())
    off = r.model_copy(deep=True, update={'active_index': 1})
    assert not state(apply_action_result(off, record_combat_events(off, [shield()]))).enhanced
    r = apply_action_result(r, record_combat_events(r, [shield()]))
    assert state(r).enhanced and geo(r) == [pytest.approx(.5)]
    assert geo(expire_nighttime_whispers(r, 'navia', 'enhanced')) == [pytest.approx(.2)]


# ---- 按帧战斗 --------------------------------------------------------------------------------

def hydro():
    return ActionCommand(actor='navia', action=Skill(name='hydro', element='hydro', multiplier=0),
                         timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=1, icd_frames=0))


def battle(steps):
    return simulate_battle(BattleRequest(party=party(), rotations=[Rotation(steps=steps)], log_mode='full',
                                         damage_mode='expected'))


def bonuses(result, prefix):
    out = []
    for log in result.logs:
        if log.kind == 'damage' and log.actor == NAVIA and log.details.get('action', '').startswith(prefix):
            out.append((log.frame, sum(u['values'].get('elemental_damage_bonus', 0)
                                       for u in log.details['buff_usages'] if u['name'].startswith('回声之林夜话'))))
    return out


def pickups(result):
    return [x['frame'] for x in result.reaction_outputs if x['kind'] == 'crystallize_pickup']


def test_battle_pickup_on_field_enhances_until_swap_plus_one_second():
    steps = [hydro(), ActionCommand(action='skill'), Wait(frames=60), PickUpCrystallize(),
             ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=300)]
    result = battle(steps)
    assert result.completed, result.error
    assert len(pickups(result)) == 1
    shots = bonuses(result, 'skill')
    # 第一发晶弹：窗口已开（施放时开启）但尚未拾取；第二发在拾取后、护盾庇护下。
    assert [b for _, b in shots] == [pytest.approx(.2), pytest.approx(.5)]
    swap = next(log.frame for log in result.logs if log.kind == 'swap' and log.actor == XINGQIU)
    # 退场 1 秒后强化结束（战斗终态：窗口仍在、未强化）。
    final = result.final_state['equipment'][str(NAVIA)]['effects'][SOURCE]
    assert final == {'active': True, 'enhanced': False}
    assert swap + 60 < result.duration_frames


def test_battle_swap_in_with_shield_enhances():
    steps = [Swap(actor='xingqiu'), ActionCommand(actor='xingqiu', action=Skill(name='hydro', element='hydro',
             multiplier=0), timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=1, icd_frames=0)),
             Swap(actor='navia'), ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=60),
             PickUpCrystallize(), Swap(actor='navia'), ActionCommand(action='skill'), Wait(frames=60)]
    result = battle(steps)
    assert result.completed, result.error
    assert len(pickups(result)) == 1
    # 晶片由行秋拾取（装备者不在场，不强化）；娜维娅带着结晶护盾切入后施放的晶弹强化。
    assert [b for _, b in bonuses(result, 'skill')] == [pytest.approx(.2), pytest.approx(.5)]
