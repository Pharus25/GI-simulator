"""图莱杜拉的回忆：精炼普攻攻速与普攻增伤、战技开启与重置、普攻命中叠层与冷却、退场清空与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle,
                          switch_active_member)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.tulaytullahs_remembrance.mechanics import expire_tulaytullahs_remembrance
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.artifacts import DamageType
from gi_simulator.skills.wanderer import actions as wanderer

WANDERER = 10000075
SOURCE = 'weapon:tulaytullahsremembrance'


def _request(refinement=1):
    return ActionRequest(action=wanderer.cast_skill(), party=[
        PartyMember(character=load_character('wanderer'),
                    weapon=load_weapon('tulaytullahsremembrance', refinement=refinement)),
        PartyMember(character=load_character('zhongli')),
    ])


def _step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def _state(r):
    return r.equipment_states.get(WANDERER, EquipmentState()).effect(SOURCE)


def _normal_bonus(r):
    res = calculate_action(r.model_copy(update={'action': wanderer.normal_attack_1()}))
    return sum(
        u.values.get('damage_bonus', 0.0)
        for d in res.damages
        for u in d.buff_usages
        if u.name.startswith('图莱杜拉的回忆·')
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14512
    for refinement in range(1, 6):
        load_weapon('tulaytullahsremembrance', refinement=refinement)
    mechanisms = resolve(registration.mechanisms_loader)
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])
    dmg_mech = next(m for m in mechanisms if m['id'] == f'{SOURCE}.normal_damage')
    assert dmg_mech['snapshot'] == 'live'


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_stacking_cap_reset_and_leave(refinement):
    per_sec = (3.6 + 1.2 * refinement) / 100
    r, _ = _step(_request(refinement), wanderer.cast_skill())
    assert _state(r).active and _state(r).stacks == 0

    # 普攻命中 +2 层，并进入 0.3 秒冷却；冷却内再次命中不叠层
    r, first = _step(r, wanderer.normal_attack_1())
    assert _state(r).stacks == 2
    assert _normal_bonus(r) == pytest.approx(2 * per_sec)
    # 重击不吃普攻增伤，也不叠层
    r, charged = _step(r, wanderer.charged_attack())
    assert _state(r).stacks == 2
    assert not any(u.name.startswith('图莱杜拉的回忆·') for d in charged.damages for u in d.buff_usages)

    # 恢复冷却后连续叠满 10 层上限
    for _ in range(5):
        r = expire_tulaytullahs_remembrance(r, 'wanderer', 'icd')
        r, _ = _step(r, wanderer.normal_attack_1())
    assert _state(r).stacks == 10
    assert _normal_bonus(r) == pytest.approx(10 * per_sec)

    # 再次施放战技先清零原有层数
    r, _ = _step(r, wanderer.cast_skill())
    assert _state(r).active and _state(r).stacks == 0

    # 退场移除效果
    r = expire_tulaytullahs_remembrance(r, 'wanderer', 'icd')
    r, _ = _step(r, wanderer.normal_attack_1())
    assert _state(r).stacks == 2
    left, _ = switch_active_member(r, 1)
    assert not _state(left).active and _state(left).stacks == 0


def test_battle_attack_speed_timer_and_expiry():
    def run_with_weapon(weapon_key):
        party = [
            PartyMember(character=load_character('wanderer'), weapon=load_weapon(weapon_key, refinement=1)),
            PartyMember(character=load_character('zhongli')),
        ]
        steps = [
            ActionCommand(actor='wanderer', action='skill'),
            Wait(frames=120),  # 2 秒后应通过定时器获得 2 层
            ActionCommand(actor='wanderer', action='normal'),
            ActionCommand(actor='wanderer', action='normal'),
            ActionCommand(actor='wanderer', action='normal'),
        ]
        return simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))

    tula = run_with_weapon('tulaytullahsremembrance')
    kagura = run_with_weapon('kagurasverity')
    assert tula.completed and kagura.completed
    # 10% 攻速使普攻更快结束
    assert tula.duration_frames < kagura.duration_frames
    normals = [e for e in tula.logs if e.kind == 'damage' and e.actor == WANDERER and 'normal' in e.details.get('action', '')]
    assert len(normals) >= 1
    # 首段普攻命中前已因 120 帧等待吃到至少 2 层
    assert any(b['name'].startswith('图莱杜拉的回忆·堙没的蓝宝石泪滴×') for b in normals[0].details.get('buff_usages', []))


def test_battle_attack_speed_only_during_normal_attack_state():
    # gcsim 只在普通攻击状态中计入攻速：战技后的首段普攻不加速，在首段动画内开始的第二段起加速；
    # 流浪者的重击同样按动作开始时的攻速缩放，接在普攻之后的重击也加速（与 gcsim 流浪者队帧对照一致）。
    def starts(weapon):
        party = [PartyMember(character=load_character('wanderer'), weapon=load_weapon(weapon)),
                 PartyMember(character=load_character('zhongli'))]
        steps = [ActionCommand(action=a) for a in ('skill', 'normal', 'normal', 'normal', 'charged_attack', 'normal')]
        out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps + [Wait(frames=60)])],
                                            log_mode='full'))
        assert out.completed, out.error
        return [e.frame for e in out.logs if e.kind == 'action_start' and not e.details['background']]
    tula, plain = starts('tulaytullahsremembrance'), starts('kagurasverity')
    gaps = [b - a for a, b in zip(tula, tula[1:])]
    plain_gaps = [b - a for a, b in zip(plain, plain[1:])]
    assert gaps[0] == plain_gaps[0] and gaps[1] == plain_gaps[1]  # 战技 → 一段、一段 → 二段
    assert gaps[2] < plain_gaps[2] and gaps[4] < plain_gaps[4]  # 二段 → 三段、重击 → 一段
