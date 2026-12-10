"""黎明破晓之史：精炼参数、三组独立 6 层与衰减、命中前加层、live 读取、魔导全类别加层及多人隔离。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.the_daybreak_chronicles.mechanics import expire_the_daybreak_chronicles
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.fischl import actions as fischl

SOURCE = 'weapon:thedaybreakchronicles'
FISCHL_ID = 10000031


def make_request(refinement=1, *, teammates=('kaedeharakazuha',), action=None, active_index=0):
    party = [
        PartyMember(
            character=load_character('fischl'),
            weapon=load_weapon('thedaybreakchronicles', refinement=refinement),
        ),
        *[PartyMember(character=load_character(key)) for key in teammates],
    ]
    return ActionRequest(
        action=action or fischl.cast_normal(1),
        party=party,
        active_index=active_index,
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15515
    assert registration.metadata.name == '黎明破晓之史'
    mechanisms = resolve(registration.mechanisms_loader)
    assert mechanisms[0].get('snapshot') == 'live'
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_initial_decay_and_pre_hit_stacks(refinement):
    per_stack = (7.5 + 2.5 * refinement) / 100
    max_bonus = 6 * per_stack

    # 初始各 6 层
    r0 = make_request(refinement)
    for dt in ('normal', 'skill', 'burst'):
        buffs = resolve_member_snapshot(r0, 0, damage_type=dt).buffs
        assert sum(b.damage_bonus for b in buffs if '黎明破晓之史' in b.name) == pytest.approx(max_bonus)

    # 重击不吃普攻/战技/爆发加成
    buffs_ca = resolve_member_snapshot(r0, 0, damage_type='charged').buffs
    assert sum(b.damage_bonus for b in buffs_ca if '黎明破晓之史' in b.name) == 0.0

    # 普攻衰减 2 层 -> 剩 4 层，战技/爆发仍为 6 层
    r_dec = expire_the_daybreak_chronicles(
        expire_the_daybreak_chronicles(r0, FISCHL_ID, 'normal_decay'),
        FISCHL_ID,
        'normal_decay',
    )
    assert r_dec.equipment_states[FISCHL_ID].effect(SOURCE).normal_stacks == 4
    assert r_dec.equipment_states[FISCHL_ID].effect(SOURCE).skill_stacks == 6
    assert r_dec.equipment_states[FISCHL_ID].effect(SOURCE).burst_stacks == 6

    # 非魔女会（只有菲谢尔 1 名）：普攻命中前 +1 层 -> 本次命中即吃到 5 层
    res_hit = calculate_action(r_dec)
    usage = next(u for u in res_hit.damages[0].buff_usages if u.name.startswith('黎明破晓之史·普攻'))
    assert usage.name == '黎明破晓之史·普攻×5'
    assert usage.values['damage_bonus'] == pytest.approx(5 * per_stack)
    r_after = apply_action_result(r_dec, res_hit)
    assert r_after.equipment_states[FISCHL_ID].effect(SOURCE).normal_stacks == 5

    # 0.1 秒间隔未恢复时再次普攻命中不加层
    r_after2 = apply_action_result(r_after, calculate_action(r_after))
    assert r_after2.equipment_states[FISCHL_ID].effect(SOURCE).normal_stacks == 5

    # 恢复间隔后再次命中加到上限 6 层
    r_ready = expire_the_daybreak_chronicles(r_after2, FISCHL_ID, 'normal_icd')
    r_after3 = apply_action_result(r_ready, calculate_action(r_ready))
    assert r_after3.equipment_states[FISCHL_ID].effect(SOURCE).normal_stacks == 6


def test_hexerei_secret_rite_all_categories_and_isolation():
    # 魔女会 >= 2 人（菲谢尔 + 砂糖）：一次战技命中使普攻/战技/爆发全类别各 +2 层，后台亦可触发
    r_hex = make_request(1, teammates=('sucrose',), action=fischl.cast_skill(), active_index=1)
    for key in ('normal_decay', 'skill_decay', 'burst_decay'):
        for _ in range(3):
            r_hex = expire_the_daybreak_chronicles(r_hex, FISCHL_ID, key)
    state_before = r_hex.equipment_states[FISCHL_ID].effect(SOURCE)
    assert (state_before.normal_stacks, state_before.skill_stacks, state_before.burst_stacks) == (3, 3, 3)

    res_hex = calculate_action(r_hex)
    usage = next(u for u in res_hex.damages[0].buff_usages if u.name.startswith('黎明破晓之史·战技'))
    assert usage.name == '黎明破晓之史·战技×5'
    r_hex_after = apply_action_result(r_hex, res_hex)
    state_after = r_hex_after.equipment_states[FISCHL_ID].effect(SOURCE)
    assert (state_after.normal_stacks, state_after.skill_stacks, state_after.burst_stacks) == (5, 5, 5)
    # 0.1 秒间隔仅锁定命中的类别（战技），普攻/爆发仍可触发
    assert state_after.skill_icd_ready is False
    assert state_after.normal_icd_ready is True
    assert state_after.burst_icd_ready is True

    # 未命中不叠层
    r_miss = r_hex.model_copy(update={'hit': False})
    r_miss_after = apply_action_result(r_miss, calculate_action(r_miss))
    state_miss = r_miss_after.equipment_states[FISCHL_ID].effect(SOURCE)
    assert (state_miss.normal_stacks, state_miss.skill_stacks, state_miss.burst_stacks) == (3, 3, 3)

    # 多人同武器状态隔离
    party = [
        PartyMember(character=load_character('fischl'), weapon=load_weapon('thedaybreakchronicles', refinement=1)),
        PartyMember(character=load_character('yelan'), weapon=load_weapon('thedaybreakchronicles', refinement=2)),
    ]
    r_multi = ActionRequest(action=fischl.cast_normal(1), party=party)
    r_multi = expire_the_daybreak_chronicles(r_multi, FISCHL_ID, 'normal_decay')
    r_multi_after = apply_action_result(r_multi, calculate_action(r_multi))
    assert r_multi_after.equipment_states[FISCHL_ID].effect(SOURCE).normal_stacks == 6
    assert 10000060 not in r_multi_after.equipment_states
