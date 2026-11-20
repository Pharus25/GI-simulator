"""天之美赐：描述校验、二件套充能、魔女会装备者的天光之引、魔导·秘仪下的凡世颂歌、同元素不叠加与按帧战斗。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.catalog.affiliations import hexerei_count, is_hexerei, secret_rite
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.celestial_gift.definition import MECHANISMS
from gi_simulator.equipment.artifacts.celestial_gift.mechanics import expire_celestial_gift
from gi_simulator.equipment.artifacts.celestial_gift.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.sucrose import actions as sucrose

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
SUCROSE = 10000043
SOURCE = 'artifact:celestialgift'


def build(pieces=4):
    return artifacts_from_stats(main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery',
                                                circlet='elemental_mastery'),
                                substats={}, sets={'celestialgift': pieces} if pieces else {})


def request(team=('xingqiu',), pieces=4, holder='sucrose'):
    party = [PartyMember(character=load_character(holder), artifacts=build(pieces)),
             *(PartyMember(character=load_character(k)) for k in team)]
    return ActionRequest(action=sucrose.cast_skill(), party=party)


def cast(r):
    r = r.model_copy(deep=True, update={'action': sucrose.cast_skill()})
    return apply_action_result(r, calculate_action(r))


def bonuses(r, index):
    result = {}
    for buff in collect_member_buffs(r, index):
        if buff.name.startswith('天之美赐'):
            for element, value in buff.elemental_damage_bonus.items():
                result[element] = result.get(element, 0) + value
    return result


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15045
    validate_record(read_json('ChineseSimplified/artifacts/celestialgift.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '元素充能效率提高20%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_hexerei_catalog():
    party = request(('varka', 'xingqiu')).party
    assert is_hexerei(load_character('sucrose')) and is_hexerei('varka') and not is_hexerei('xingqiu')
    assert hexerei_count(party) == 2 and secret_rite(party) and not secret_rite(request().party)


def test_guidance_without_secret_rite():
    r = cast(request())
    assert bonuses(r, 0) == {Element.ANEMO: pytest.approx(.2)} and bonuses(r, 1) == {Element.ANEMO: pytest.approx(.2)}
    assert not bonuses(cast(request(pieces=2)), 1)
    assert not bonuses(request(), 1)


def test_non_hexerei_holder_gains_nothing():
    from gi_simulator.skills.kazuha import actions as kazuha
    r = ActionRequest(action=kazuha.cast_skill(), party=[
        PartyMember(character=load_character('kaedeharakazuha'), artifacts=build()),
        PartyMember(character=load_character('sucrose'))])
    r = apply_action_result(r, calculate_action(r))
    assert not bonuses(r, 0) and not bonuses(r, 1)


def test_hymn_with_secret_rite_adds_active_element():
    r = cast(request(('varka', 'xingqiu')))
    assert bonuses(r, 1) == {Element.ANEMO: pytest.approx(.4)}  # 当前场上为砂糖：同元素不重复
    swapped = r.model_copy(deep=True, update={'active_index': 2})
    assert bonuses(swapped, 0) == {Element.ANEMO: pytest.approx(.4), Element.HYDRO: pytest.approx(.4)}
    expired = expire_celestial_gift(swapped, 'sucrose')
    assert bonuses(expired, 0) == {Element.ANEMO: pytest.approx(.4)}


def test_same_element_does_not_stack():
    party = [PartyMember(character=load_character('sucrose'), artifacts=build()),
             PartyMember(character=load_character('varka'), artifacts=build()), PartyMember(character=load_character('xingqiu'))]
    r = ActionRequest(action=sucrose.cast_skill(), party=party)
    r = cast(r)
    from gi_simulator.skills.varka import actions as varka
    r = r.model_copy(deep=True, update={'action': varka.cast_skill(), 'caster_index': 1, 'active_index': 1})
    r = apply_action_result(r, calculate_action(r))
    assert bonuses(r, 2) == {Element.ANEMO: pytest.approx(.4)}


def test_battle_guidance_lasts_twenty_seconds():
    def run(wait):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('sucrose'), artifacts=build()),
                   PartyMember(character=load_character('xingqiu'))],
            rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=wait)])],
            log_mode='full'))
        assert out.completed, out.error
        return [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'celestialgift.anemo']
    logs = run(60)
    assert {e.details['operation'] for e in logs} >= {'refresh'}
    assert any(e.details['operation'] == 'expire' for e in run(20 * 60 + 30))
