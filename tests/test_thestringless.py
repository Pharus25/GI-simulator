"""绝弦：精炼参数与元素战技 / 元素爆发增伤。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.the_stringless.definition import MECHANISMS
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.fischl import actions as fs


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:thestringless').identity == 15402
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_skill_and_burst_bonus(refinement):
    r = ActionRequest(action=fs.cast_skill(), party=[PartyMember(
        character=load_character('fischl'), weapon=load_weapon('thestringless', refinement=refinement))])
    expected = (18 + 6 * refinement) / 100
    for kind in ('skill', 'burst'):
        found = [b for b in resolve_member_snapshot(r, 0, damage_type=kind).buffs if b.name == '绝弦']
        assert [b.damage_bonus for b in found] == [pytest.approx(expected)]
    assert not [b for b in resolve_member_snapshot(r, 0, damage_type='normal').buffs if b.name == '绝弦']
