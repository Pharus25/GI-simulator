"""昔日宗室之仪：描述校验、二件套爆发增伤、四件套施放爆发的全队攻击力、不叠加与按帧到期。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.effects import active_buffs
from gi_simulator.equipment.artifacts.noblesse_oblige.definition import MECHANISMS
from gi_simulator.equipment.artifacts.noblesse_oblige.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.shenhe import actions as shenhe
from gi_simulator.skills.skirk import actions as skirk

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage')


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'noblesseoblige': pieces} if pieces else {})


def request(pieces=4, partner_pieces=0, action=None):
    return ActionRequest(action=action or shenhe.cast_burst(), party=[
        PartyMember(character=load_character('shenhe'), artifacts=build(pieces)),
        PartyMember(character=load_character('skirk'), artifacts=build(partner_pieces))])


def party_attack(r, index):
    return [b.attack_percent for b in active_buffs(r.party[index].buffs) if b.name == '昔日宗室之仪·攻击力']


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:noblesseoblige').identity == 15007
    validate_record(read_json('ChineseSimplified/artifacts/noblesseoblige.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '元素爆发造成的伤害提升20%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,multiplier', [(0, 1), (2, 1.2), (4, 1.2)])
def test_two_piece_burst_bonus(pieces, multiplier):
    result = calculate_action(request(pieces))
    # 申鹤爆发同时享受突破一冰伤与领域减抗，只比较增伤区里来自套装的部分。
    base = calculate_action(request(0)).damages[0].breakdown.damage_bonus_multiplier
    assert result.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(base + multiplier - 1)
    skill = calculate_action(request(pieces, action=shenhe.cast_skill())).damages[0].breakdown
    assert skill.damage_bonus_multiplier == pytest.approx(
        calculate_action(request(0, action=shenhe.cast_skill())).damages[0].breakdown.damage_bonus_multiplier)


def test_four_piece_party_attack_on_burst_cast():
    r = request(4)
    result = calculate_action(r)
    effects = [e for e in result.applied_effects if e.effect_id == 'noblesseoblige']
    assert [e.target_index for e in effects] == [0, 1] and {e.duration for e in effects} == {12}
    r = apply_action_result(r, result)
    assert party_attack(r, 0) == [pytest.approx(.2)] and party_attack(r, 1) == [pytest.approx(.2)]
    # 施放时即生效，装备者自己的这次爆发也享受（gcsim 的个别角色特例未模拟）。
    assert any(u.name == '昔日宗室之仪·攻击力' for u in result.damages[0].buff_usages or [])


@pytest.mark.parametrize('pieces,action', [(2, shenhe.cast_burst()), (4, shenhe.cast_skill()),
                                           (4, shenhe.cast_field_tick())])
def test_no_party_attack_without_four_pieces_or_burst_cast(pieces, action):
    r = request(pieces, action=action)
    if action.key == 'field_tick':
        r = apply_action_result(request(0), calculate_action(request(0)))
        r.party[0].artifacts = build(4)
        r = r.model_copy(update={'action': action})
    result = calculate_action(r)
    assert not [e for e in result.applied_effects if e.effect_id == 'noblesseoblige']


def test_multiple_holders_do_not_stack_and_skirk_burst_counts():
    from gi_simulator.skills.skirk.models import SkirkState
    r = request(4, 4)
    r.character_states[10000114] = SkirkState(subtlety=60)
    r = r.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': skirk.cast_burst_ruin()})
    r = apply_action_result(r, calculate_action(r))
    r = r.model_copy(update={'caster_index': 0, 'active_index': 0, 'action': shenhe.cast_burst()})
    r = apply_action_result(r, calculate_action(r))
    assert party_attack(r, 0) == [pytest.approx(.2)] and party_attack(r, 1) == [pytest.approx(.2)]


def test_battle_party_attack_expires_after_twelve_seconds():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('shenhe'), artifacts=build(4)),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'shenhe': {'energy': 80}},
        rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=800)])], log_mode='full'))
    assert out.completed, out.error
    logs = [(e.frame, e.details['operation']) for e in out.logs if e.kind == 'buff' and e.details['effect'] == 'noblesseoblige']
    assert logs[:2] == [(0, 'refresh'), (0, 'refresh')] and logs[-2:] == [(720, 'expire'), (720, 'expire')]
