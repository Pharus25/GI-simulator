"""最初的大魔术：精炼参数、重击增伤、按同元素人数计层（至多 3 层）及多人隔离。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.lyney import actions as lyney

SOURCE = 'weapon:thefirstgreatmagic'


def make_request(refinement=1, *, teammates=('bennett', 'xiangling'), action=None):
    party = [
        PartyMember(
            character=load_character('lyney'),
            weapon=load_weapon('thefirstgreatmagic', refinement=refinement),
        ),
        *[PartyMember(character=load_character(key)) for key in teammates],
    ]
    return ActionRequest(action=action or lyney.cast_charged_attack(hold=2), party=party)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15512
    assert registration.metadata.name == '最初的大魔术'
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_charged_bonus_and_same_element_atk_tiers(refinement):
    expected_charged = (12 + 4 * refinement) / 100
    expected_atk_1 = (12 + 4 * refinement) / 100
    expected_atk_2 = 2 * expected_atk_1
    expected_atk_3 = 3 * expected_atk_1

    # 1 名同元素（仅自己）
    r1 = make_request(refinement, teammates=('kaedeharakazuha', 'furina'))
    buffs_1 = resolve_member_snapshot(r1, 0, damage_type='charged').buffs
    assert sum(b.damage_bonus for b in buffs_1 if b.name == '最初的大魔术') == pytest.approx(expected_charged)
    assert sum(b.attack_percent for b in buffs_1 if '手法' in b.name) == pytest.approx(expected_atk_1)
    # 队友不吃持有者的攻击力加成
    assert sum(b.attack_percent for b in resolve_member_snapshot(r1, 1).buffs if '手法' in b.name) == 0.0

    # 2 名同元素（林尼 + 班尼特）
    r2 = make_request(refinement, teammates=('bennett', 'kaedeharakazuha'))
    buffs_2 = resolve_member_snapshot(r2, 0).buffs
    assert sum(b.attack_percent for b in buffs_2 if '手法' in b.name) == pytest.approx(expected_atk_2)

    # 3 名同元素（林尼 + 班尼特 + 香菱）
    r3 = make_request(refinement, teammates=('bennett', 'xiangling'))
    buffs_3 = resolve_member_snapshot(r3, 0).buffs
    assert sum(b.attack_percent for b in buffs_3 if '手法' in b.name) == pytest.approx(expected_atk_3)

    # 4 名同元素仍以 3 层为上限
    r4 = make_request(refinement, teammates=('bennett', 'xiangling', 'amber'))
    buffs_4 = resolve_member_snapshot(r4, 0).buffs
    assert sum(b.attack_percent for b in buffs_4 if '手法' in b.name) == pytest.approx(expected_atk_3)


def test_charged_vs_skill_damage_and_multiple_holders():
    r_charged = make_request(1, teammates=('bennett', 'xiangling'), action=lyney.cast_charged_attack(hold=2))
    res_charged = calculate_action(r_charged)
    assert any(u.name == '最初的大魔术' for u in res_charged.damages[0].buff_usages)
    assert any('手法×3' in u.name for u in res_charged.damages[0].buff_usages)

    r_skill = make_request(1, teammates=('bennett', 'xiangling'), action=lyney.cast_skill())
    res_skill = calculate_action(r_skill)
    assert not any(u.name == '最初的大魔术' for u in res_skill.damages[0].buff_usages)
    assert any('手法×3' in u.name for u in res_skill.damages[0].buff_usages)

    # 两名同武器持有者各自独立按自身元素计层
    party = [
        PartyMember(character=load_character('lyney'), weapon=load_weapon('thefirstgreatmagic', refinement=1)),
        PartyMember(character=load_character('amber'), weapon=load_weapon('thefirstgreatmagic', refinement=2)),
        PartyMember(character=load_character('yelan')),
    ]
    r_multi = ActionRequest(action=lyney.cast_charged_attack(hold=2), party=party)
    assert sum(b.attack_percent for b in resolve_member_snapshot(r_multi, 0).buffs if '手法' in b.name) == pytest.approx(0.32)
    assert sum(b.attack_percent for b in resolve_member_snapshot(r_multi, 1).buffs if '手法' in b.name) == pytest.approx(0.40)
    assert sum(b.attack_percent for b in resolve_member_snapshot(r_multi, 2).buffs if '手法' in b.name) == 0.0
