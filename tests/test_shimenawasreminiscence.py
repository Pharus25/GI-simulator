"""追忆之注连：描述校验、二件套攻击力、四件套施放战技流失 15 点能量开启 10 秒普攻 / 重击 / 下落增伤（显式接口与按帧战斗）。"""
from pathlib import Path

import pytest
from pydantic import ValidationError

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.shimenawasreminiscence.definition import MECHANISMS, WINDOW_KEY
from gi_simulator.equipment.artifacts.shimenawasreminiscence.mechanics import expire_in_place
from gi_simulator.equipment.artifacts.shimenawasreminiscence.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.events import EnergyEvent
from gi_simulator.skills.eula import actions as eula

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='physical_damage_bonus', circlet='crit_damage')
EULA = 10000051
SOURCE = 'artifact:shimenawasreminiscence'
NAME = '追忆之注连'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'shimenawasreminiscence': pieces} if pieces else {})


def request(pieces=4, *, energy=80, active=0):
    return ActionRequest(action=eula.cast_skill(), active_index=active, caster_index=0,
                         equipment_states={EULA: EquipmentState(energy=energy)}, party=[
        PartyMember(character=load_character('eula'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def active(r):
    return r.equipment_states[EULA].effect(SOURCE).active


def drains(result):
    return [e for e in result.energy_events if e.kind == 'energy_drain']


def used(result):
    return any(u.name == NAME for d in result.damages for u in d.buff_usages)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15019
    validate_record(read_json('ChineseSimplified/artifacts/shimenawasreminiscence.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .18), (4, .18)])
def test_two_piece_attack(pieces, bonus):
    found = [b.attack_percent for b in collect_member_buffs(request(pieces), 0) if b.name == '追忆之注连·2件套']
    assert sum(found) == pytest.approx(bonus)


def test_skill_cast_drains_energy_and_opens_window():
    r, result = step(request(), eula.cast_skill())
    assert active(r)
    (drain,) = drains(result)
    assert (drain.target_id, drain.amount) == (EULA, 15)
    assert not used(result)  # 战技伤害不受益
    for action in (eula.cast_normal_attack(1), eula.cast_charged_attack(), eula.cast_low_plunge()):
        _, hit = step(r, action)
        assert used(hit)
    _, burst = step(r, eula.cast_burst())
    assert not used(burst)
    # 窗口期间再次施放战技不再触发。
    _, again = step(r, eula.cast_skill())
    assert not drains(again)
    r = r.model_copy(deep=True)
    expire_in_place(r.equipment_states[EULA].effect(SOURCE), WINDOW_KEY)
    _, normal = step(r, eula.cast_normal_attack(1))
    assert not used(normal)


@pytest.mark.parametrize('energy,triggered', [(15, True), (14.9, False), (0, False)])
def test_energy_threshold(energy, triggered):
    r, result = step(request(energy=energy), eula.cast_skill())
    assert active(r) is triggered and bool(drains(result)) is triggered


def test_needs_four_pieces_holder_on_field_and_skill_cast():
    r, result = step(request(2), eula.cast_skill())
    assert not drains(result)
    r, result = step(request(active=1), eula.cast_skill())
    assert not active(r)
    r, result = step(request(), eula.cast_burst())
    assert not active(r) and not drains(result)


def test_energy_drain_event_needs_target():
    with pytest.raises(ValidationError):
        EnergyEvent(kind='energy_drain', source_id=EULA, amount=15, reason=NAME)


def battle(steps):
    party = [PartyMember(character=load_character('eula'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    return result


def test_battle_drains_energy_and_window_lasts_ten_seconds():
    result = battle([ActionCommand(action='skill'), ActionCommand(action='normal'), Wait(frames=600),
                     ActionCommand(action='normal')])
    drain = [e for e in result.logs if e.kind == 'energy' and e.details['reason'] == NAME]
    assert len(drain) == 1 and drain[0].details['before'] - drain[0].details['after'] == pytest.approx(15)
    normals = [NAME in [u['name'] for u in e.details['buff_usages']] for e in result.logs
               if e.kind == 'damage' and e.actor == EULA and '一段' in e.details['skill']]
    assert normals == [True, False]


def test_battle_low_energy_does_not_trigger():
    result = battle([ActionCommand(action='burst'), ActionCommand(action='skill'), ActionCommand(action='normal')])
    assert not [e for e in result.logs if e.kind == 'energy' and e.details.get('reason') == NAME]
    assert not any(NAME in [u['name'] for u in e.details['buff_usages']] for e in result.logs
                   if e.kind == 'damage' and e.actor == EULA)
