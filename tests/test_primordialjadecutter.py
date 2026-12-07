"""磐岩结绿：精炼参数、生命值提升与按生命值上限（不含换算结果）获得的攻击力。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing


def request(refinement=1, *, active=0):
    return ActionRequest(action=keqing.cast_normal_attack(1), active_index=active, party=[
        PartyMember(character=load_character('keqing'), weapon=load_weapon('primordialjadecutter', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def test_registration_and_mechanisms():
    registration = equipment_registration('weapon:primordialjadecutter')
    assert registration.identity == 11505
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_hp_and_attack_from_hp(refinement):
    hp_percent, per = (15 + 5 * refinement) / 100, (.9 + .3 * refinement) / 100
    r = request(refinement)
    stats = resolve_member_stats(r, 0)
    buff = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '磐岩结绿')
    assert buff.hp_percent == pytest.approx(hp_percent)
    assert buff.flat_attack == pytest.approx(stats['hp'] * per)
    # 后台同样生效（常驻）。
    off = resolve_member_snapshot(request(refinement, active=1), 0).buffs
    assert next(b for b in off if b.name == '磐岩结绿').flat_attack == pytest.approx(stats['hp'] * per)


def test_conversion_enters_attack():
    # 同一角色与武器基础属性下，R5 与 R1 的攻击力差只来自换算部分（生命值上限也随精炼变化）。
    low, high = resolve_member_stats(request(1), 0), resolve_member_stats(request(5), 0)
    assert high['attack'] - low['attack'] == pytest.approx(high['hp'] * .024 - low['hp'] * .012)
    assert high['hp'] > low['hp']
