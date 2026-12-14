"""冰风迷途的勇士：描述校验、二件套常驻、四件套按敌人冰元素/冻结状态的暴击率与按帧战斗。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Swap,
                          Wait, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.blizzard_strayer.definition import MECHANISMS
from gi_simulator.equipment.artifacts.blizzard_strayer.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.shenhe import actions as shenhe

from pathlib import Path
FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage')


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'blizzardstrayer': pieces} if pieces else {})


def request(pieces=4, auras=None):
    contexts = None if auras is None else [HitContext(enemy_auras=auras)]
    return ActionRequest(action=shenhe.cast_skill(), hit_contexts=contexts,
                         party=[PartyMember(character=load_character('shenhe'), artifacts=build(pieces))])


def crit(result):
    return result.damages[0].effective_crit_rate


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:blizzardstrayer').identity == 14001
    validate_record(read_json('ChineseSimplified/artifacts/blizzardstrayer.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '获得15%冰元素伤害加成。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (2, .15), (4, .15)])
def test_two_piece_cryo_bonus(pieces, bonus):
    r = request(pieces)
    found = [b for b in collect_member_buffs(r, 0) if b.name == '冰风迷途的勇士·2件套']
    assert sum(b.elemental_damage_bonus.get(Element.CRYO, 0) for b in found) == pytest.approx(bonus)


@pytest.mark.parametrize('auras,extra', [([], 0), (['hydro'], 0), (['cryo'], .2), (['frozen'], .4),
                                         (['cryo', 'frozen'], .4)])
def test_four_piece_crit_by_enemy_state(auras, extra):
    base = crit(calculate_action(request(auras=[])))
    assert crit(calculate_action(request(auras=auras))) == pytest.approx(base + extra)


def test_unknown_aura_and_two_piece_give_no_crit():
    base = crit(calculate_action(request(auras=[])))
    assert crit(calculate_action(request())) == pytest.approx(base)
    assert crit(calculate_action(request(2, auras=['frozen']))) == pytest.approx(base)


def battle(pieces):
    shenhe_member = PartyMember(character=load_character('shenhe'), artifacts=build(pieces))
    r = BattleRequest(party=[shenhe_member, PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=[Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                                 Swap(actor='shenhe'), ActionCommand(action='skill'),
                                                 ActionCommand(action='normal_attack_1'), Wait(frames=30)])],
                      log_mode='full')
    return simulate_battle(r)


def test_battle_freeze_hit_is_judged_before_its_own_reaction():
    out = battle(4)
    assert out.completed, out.error
    skill, normal = [e for e in out.logs if e.kind == 'damage' and e.actor == 10000063][:2]
    assert skill.details['reaction'] is None
    # 申鹤的冰元素战技冻结带水的敌人：gcsim 在反应前判断附着，造成冻结的这一段不吃加成，下一段才有。
    assert '冰风迷途的勇士·冻结' not in [u['name'] for u in skill.details['buff_usages']]
    assert '冰风迷途的勇士·冻结' in [u['name'] for u in normal.details['buff_usages']]
    plain = battle(2)
    hit2 = next(e for e in plain.logs if e.kind == 'damage' and e.actor == 10000063)
    assert not [u for u in hit2.details['buff_usages'] if u['name'].startswith('冰风迷途的勇士·') and not u['name'].endswith('件套')]
