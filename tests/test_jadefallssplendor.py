"""碧落之珑：精炼参数、爆发与后台护盾触发、生命值转元素伤害加成与上限、延迟回能与 3 秒到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.jadefalls_splendor.mechanics import expire_jadefalls_splendor
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.baizhu import actions as baizhu

BAIZHU = 10000082
SOURCE = 'weapon:jadefallssplendor'


def _state(r):
    return r.equipment_states.get(BAIZHU, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14505
    for refinement in range(1, 6):
        load_weapon('jadefallssplendor', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_burst_and_hp_conversion_by_refinement(refinement):
    per_1000 = (0.1 + 0.2 * refinement) / 100
    cap = (4 + 8 * refinement) / 100
    r = ActionRequest(action=baizhu.cast_burst(), party=[
        PartyMember(character=load_character('baizhu'),
                    weapon=load_weapon('jadefallssplendor', refinement=refinement)),
    ])
    res = calculate_action(r)
    r2 = apply_action_result(r, res)
    assert _state(r2).active

    snap = resolve_member_snapshot(r2, 0)
    expected = min(cap, snap.stats['hp'] / 1000.0 * per_1000)
    dmg_res = calculate_action(r2.model_copy(update={'action': baizhu.cast_skill()}))
    jade_usage = next(u for d in dmg_res.damages for u in d.buff_usages if u.name == '碧落之珑·定土玉圭')
    assert jade_usage.values['elemental_damage_bonus'] == pytest.approx(expected)

    expired = expire_jadefalls_splendor(r2, 'baizhu')
    assert not _state(expired).active


def test_off_field_shield_event_triggers_and_battle_energy():
    # 白术退场后台时爆发周期刷出护盾，依然触发「定土玉圭」并恢复能量
    party = [
        PartyMember(character=load_character('baizhu'), weapon=load_weapon('jadefallssplendor', refinement=1)),
        PartyMember(character=load_character('zhongli')),
    ]
    steps = [
        ActionCommand(actor='baizhu', action='burst'),
        Swap(actor='zhongli'),
        Wait(frames=400),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], seed=1, log_mode='full'))
    assert out.completed, out.error
    jade_energy = [e for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '碧落之珑']
    assert len(jade_energy) >= 1
    assert all((e.details['after'] - e.details['before']) == pytest.approx(4.5) for e in jade_energy)
    assert all(e.actor == BAIZHU for e in jade_energy)
    # 确认 ShieldEvent 模型在显式上下文中能识别
    ev = ShieldEvent(source_id=BAIZHU, shield_type='character', element='dendro', absorption=1000.0, duration=2.5)
    assert ev.source_id == BAIZHU
