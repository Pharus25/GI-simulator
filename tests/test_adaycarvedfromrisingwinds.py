"""风起之日：描述校验、二件套攻击力、四件套命中后 6 秒攻击力（魔女会成员另加暴击率、后台也能触发）。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.adaycarvedfromrisingwinds.definition import MECHANISMS, WINDOW_KEY
from gi_simulator.equipment.artifacts.adaycarvedfromrisingwinds.mechanics import expire_in_place
from gi_simulator.equipment.artifacts.adaycarvedfromrisingwinds.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.fischl import actions as fischl
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage')
KEQING, FISCHL = 10000042, 10000031
SOURCE = 'artifact:adaycarvedfromrisingwinds'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'adaycarvedfromrisingwinds': pieces} if pieces else {})


def request(holder='keqing', pieces=4, *, active=0):
    action = keqing.cast_normal_attack(1) if holder == 'keqing' else fischl.cast_skill()
    return ActionRequest(action=action, active_index=active, caster_index=0, party=[
        PartyMember(character=load_character(holder), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def active(r, identity=KEQING):
    return r.equipment_states.get(identity, EquipmentState()).effect(SOURCE).active


def blessing(r):
    found = [b for b in collect_member_buffs(r, 0) if b.name.startswith('风起之日·风与牧歌')]
    return [(b.name.rsplit('的', 1)[1], b.attack_percent, b.crit_rate) for b in found]


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15044
    validate_record(read_json('ChineseSimplified/artifacts/adaycarvedfromrisingwinds.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .18), (4, .18)])
def test_two_piece_attack(pieces, bonus):
    found = [b.attack_percent for b in collect_member_buffs(request(pieces=pieces), 0) if b.name == '风起之日·2件套']
    assert sum(found) == pytest.approx(bonus)


@pytest.mark.parametrize('action', [keqing.cast_normal_attack(1), keqing.cast_charged_attack(), keqing.cast_skill(),
                                    keqing.cast_burst()])
def test_hits_grant_blessing(action):
    r, result = step(request(), action)
    assert active(r) and blessing(r) == [('眷怜', pytest.approx(.25), 0)]
    assert not any('风与牧歌' in u.name for u in result.damages[0].buff_usages)  # 命中后生效
    r = r.model_copy(deep=True)
    expire_in_place(r.equipment_states[KEQING].effect(SOURCE), WINDOW_KEY)
    assert blessing(r) == []


def test_plunge_does_not_trigger_and_two_pieces_do_nothing():
    r, _ = step(request(), keqing.cast_low_plunge())
    assert not active(r)
    r, _ = step(request(pieces=2), keqing.cast_skill())
    assert not active(r)


def test_hexerei_member_gets_resolve_and_off_field_hits_trigger():
    r, _ = step(request('fischl', active=1), fischl.cast_skill(), active_index=1)
    assert active(r, FISCHL)  # 后台命中也能触发
    assert blessing(r) == [('决意', pytest.approx(.25), pytest.approx(.2))]


def test_battle_oz_refreshes_blessing_while_off_field():
    party = [PartyMember(character=load_character('fischl'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    steps = [ActionCommand(action='skill'), Swap(actor='zhongli'), Wait(frames=500)]
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    swap = next(e.frame for e in result.logs if e.kind == 'swap')
    oz = [e.frame for e in result.logs if e.kind == 'damage' and e.actor == FISCHL and e.frame > swap]
    refresh = [e.frame for e in result.logs if e.kind == 'state' and e.actor == FISCHL
               and e.details['key'] == WINDOW_KEY]
    assert oz and set(oz) <= set(refresh)  # 奥兹的每次后台攻击都刷新 6 秒
    assert not [e for e in result.logs if e.kind == 'state_expire' and e.details.get('key') == WINDOW_KEY
                and e.frame < oz[-1]]
