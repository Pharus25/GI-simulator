"""昔时之歌：描述校验、二件套治疗加成、渴盼记录、彼时的浪潮附加伤害与次数、多名装备者与按帧战斗。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.song_of_days_past.definition import MECHANISMS
from gi_simulator.equipment.artifacts.song_of_days_past.mechanics import expire_song
from gi_simulator.equipment.artifacts.song_of_days_past.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.vodyanitsa import actions as vody
from gi_simulator.skills.xingqiu import actions as xingqiu

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
VODYANITSA = 10000140
XINGQIU = 10000025
SOURCE = 'artifact:songofdayspast'


def build(pieces=4):
    return artifacts_from_stats(main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='healing_bonus'),
                                substats={}, sets={'songofdayspast': pieces} if pieces else {})


def request(pieces=4, xingqiu_pieces=0):
    return ActionRequest(action=vody.cast_skill(), party=[
        PartyMember(character=load_character('vodyanitsa'), artifacts=build(pieces)),
        PartyMember(character=load_character('xingqiu'), artifacts=build(xingqiu_pieces) if xingqiu_pieces else None)])


def step(r, action, caster=0, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r, owner=VODYANITSA):
    return r.equipment_states.get(owner, EquipmentState()).effect(SOURCE)


def healed(r):
    r, _ = step(r, vody.cast_skill())
    r, result = step(r, vody.cast_healing_tick())
    return r, sum(h.healing.amount for h in result.healings)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15033
    validate_record(read_json('ChineseSimplified/artifacts/songofdayspast.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '治疗加成提高15%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_two_piece_healing_bonus():
    assert any(b.healing_bonus == pytest.approx(.15) for b in collect_member_buffs(request(2), 0))


def test_yearning_records_then_waves_add_damage():
    r, amount = healed(request())
    assert state(r).yearning and state(r).recorded == pytest.approx(amount)
    r, more = step(r, vody.cast_healing_tick())
    total = amount + sum(h.healing.amount for h in more.healings)
    assert state(r).recorded == pytest.approx(min(15000, total))
    r = expire_song(r, 'vodyanitsa', 'yearning')
    assert state(r).waves == 5 and state(r).wave_damage == pytest.approx(min(15000, total) * .08)
    on_field = r.model_copy(deep=True, update={'active_index': 1})
    _, base = step(request().model_copy(update={'active_index': 1}), xingqiu.cast_skill(), caster=1)
    after, boosted = step(on_field, xingqiu.cast_skill(), caster=1)
    hits = len(boosted.damages)
    assert boosted.damages[0].breakdown.additive_base_damage == pytest.approx(state(r).wave_damage)
    assert state(after).waves == 5 - hits
    for _ in range(4):
        after, _ = step(after, xingqiu.cast_normal_attack(1), caster=1)
    assert state(after).waves == 0 and state(after).wave_damage == 0


def test_off_field_hits_do_not_consume():
    r, _ = healed(request())
    r = expire_song(r, 'vodyanitsa', 'yearning')
    after, result = step(r, xingqiu.cast_skill(), caster=1)  # 行秋不在场
    assert state(after).waves == 5 and not result.damages[0].breakdown.additive_base_damage
    assert state(expire_song(r, 'vodyanitsa', 'waves')).waves == 0


def test_multiple_holders_share_one_yearning():
    from gi_simulator.engine.effects import apply_equipment_changes
    from gi_simulator.equipment.runtime import _member_context
    from gi_simulator.equipment.artifacts.song_of_days_past.mechanics import record_healing
    from gi_simulator.models.actions import ActionEffects
    r, amount = healed(request(xingqiu_pieces=4))
    _, tick = step(r, vody.cast_healing_tick())
    # 行秋（第二名装备者）的治疗记入已在进行的渴盼，而不是另起一个。
    changes = record_healing(_member_context(r, 1), r, tick.healings)
    apply_equipment_changes(r, changes, ActionEffects())
    assert not state(r, XINGQIU).yearning and not changes.state_events
    assert state(r).recorded == pytest.approx(amount + sum(h.healing.amount for h in tick.healings))


def test_battle_yearning_converts_to_waves():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('vodyanitsa'), artifacts=build()),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=7 * 60),
                                   ActionCommand(action='normal'), Wait(frames=30)])], log_mode='full'))
    assert out.completed, out.error
    hits = [e for e in out.logs if e.kind == 'damage' and e.details['action'].startswith('normal_attack')]
    assert hits and hits[0].details['breakdown']['additive_base_damage'] > 0
