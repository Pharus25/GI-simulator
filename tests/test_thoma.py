"""托马：数据校验、显式动作机制与按帧战斗验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
    apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle,
)
from gi_simulator.catalog.characters import THOMA
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.thoma import actions as thoma
from gi_simulator.skills.thoma.definition import (
    A4_HP_BONUS, C2_EXTRA_DURATION_SECONDS, C4_ENERGY_RESTORE, DEFINITION, MECHANISMS,
)
from gi_simulator.skills.thoma.models import ThomaState

THOMA_ID = THOMA.character_id


def _party(*, cons: int = 0, ascension: int = 6, teammate: str = 'yoimiya'):
    artifacts = artifacts_from_stats(
        main_stats={'sands': 'hp_percent', 'goblet': 'hp_percent', 'circlet': 'hp_percent'},
        substats={'hp_percent': 30},
    )
    return [
        PartyMember(
            character=load_character('thoma', ascension=ascension),
            artifacts=artifacts,
            constellation=cons,
        ),
        PartyMember(character=load_character(teammate)),
    ]


def test_registration_and_upstream_data():
    registration = character_registration('thoma')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 80
    assert registration.constellation_id == 5001
    assert {item['id'] for item in MECHANISMS} >= {
        'character:thoma.skill_shield',
        'character:thoma.burst',
        'character:thoma.a1',
        'character:thoma.a4',
        'character:thoma.c1',
        'character:thoma.c2',
        'character:thoma.c4',
        'character:thoma.c6',
    }


def test_basic_attacks_and_n3_two_hits():
    party = _party()
    n3_res = calculate_action(ActionRequest(action=thoma.DEFINITION.action('normal_attack_3', 10), party=party))
    assert len(n3_res.damages) == 2
    assert n3_res.damages[0].expected == pytest.approx(n3_res.damages[1].expected)

    for key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_4', 'charged_attack',
                'plunge_collision', 'low_plunge', 'high_plunge'):
        res = calculate_action(ActionRequest(action=thoma.DEFINITION.action(key, 10), party=party))
        assert len(res.damages) == 1
        assert res.damages[0].expected > 0


def test_skill_burst_stacking_cap_a4_and_constellations():
    party_c0 = _party(cons=0, ascension=6)
    req = ActionRequest(action=thoma.cast_skill(), party=party_c0)
    hp = resolve_member_stats(req, 0)['hp']
    expected_cap = (DEFINITION.named_parameter('shield_cap_hp', 10) * hp
                    + DEFINITION.named_parameter('shield_cap_flat', 10))
    expected_skill = (DEFINITION.named_parameter('skill_shield_hp', 10) * hp
                      + DEFINITION.named_parameter('skill_shield_flat', 10))

    res1 = calculate_action(req)
    assert req.character_states.get(THOMA_ID) is None  # 原请求不被修改
    assert res1.character_states[THOMA_ID].shield_absorption == pytest.approx(expected_skill)
    assert any(t.mechanism_id == 'character:thoma.skill_shield' and t.details['absorption'] == pytest.approx(expected_skill)
               for t in res1.trace)

    req = apply_action_result(req, res1)
    assert req.character_states[THOMA_ID].a1_stacks == 1

    # 爆发：C0 持续 15 秒，无 C4 回能
    burst_req = req.model_copy(update={'action': thoma.cast_burst()})
    burst_res = calculate_action(burst_req)
    assert not burst_res.energy_events
    assert burst_res.state_events[0].duration == pytest.approx(15.0)
    req = apply_action_result(burst_req, burst_res)

    # 炽火崩破：A4 按生命值上限 2.2% 提高基础伤害，护盾吸收量叠加且不超过上限
    collapse_req = req.model_copy(update={'action': DEFINITION.action('fiery_collapse', 10)})
    collapse_res = calculate_action(collapse_req)
    assert any(u.name == '烈火攻燔' and u.values['additive_base_damage'] == pytest.approx(hp * A4_HP_BONUS)
               for u in collapse_res.damages[0].buff_usages)
    burst_shield = (DEFINITION.named_parameter('burst_shield_hp', 10) * hp
                    + DEFINITION.named_parameter('burst_shield_flat', 10))
    req = apply_action_result(collapse_req, collapse_res)
    assert req.character_states[THOMA_ID].shield_absorption == pytest.approx(min(expected_skill + burst_shield, expected_cap))

    # 多次叠加不超过上限
    for _ in range(10):
        res_e = calculate_action(req.model_copy(update={'action': thoma.cast_skill()}))
        req = apply_action_result(req, res_e)
    assert req.character_states[THOMA_ID].shield_absorption == pytest.approx(expected_cap)
    assert req.character_states[THOMA_ID].a1_stacks == 5

    # C6：C2 延长 3 秒、C4 恢复 15 能量、C6 提供 15% 普攻/重击/下落伤害加成
    party_c6 = _party(cons=6, ascension=6)
    req_c6 = ActionRequest(action=thoma.cast_burst(), party=party_c6)
    res_c6_q = calculate_action(req_c6)
    assert res_c6_q.state_events[0].duration == pytest.approx(15.0 + C2_EXTRA_DURATION_SECONDS)
    assert len(res_c6_q.energy_events) == 1
    assert res_c6_q.energy_events[0].amount == pytest.approx(C4_ENERGY_RESTORE)

    req_c6 = apply_action_result(req_c6, res_c6_q)
    res_c6_e = calculate_action(req_c6.model_copy(update={'action': thoma.cast_skill()}))
    assert any(e.effect_id == 'thoma.c6' for e in res_c6_e.applied_effects)
    req_c6 = apply_action_result(req_c6, res_c6_e)

    from gi_simulator.skills.yoimiya import actions as yoimiya
    yoimiya_normal_c0 = calculate_action(ActionRequest(
        action=yoimiya.DEFINITION.action('normal_attack_1', 10), party=party_c0, caster_index=1, active_index=1,
    ))
    yoimiya_normal_c6 = calculate_action(req_c6.model_copy(update={
        'action': yoimiya.DEFINITION.action('normal_attack_1', 10), 'caster_index': 1, 'active_index': 1,
    }))
    assert yoimiya_normal_c6.damages[0].expected > yoimiya_normal_c0.damages[0].expected


def test_battle_c1_cooldown_reduction_and_a1_swap_reset():
    # 一命：保护队友时受击减少 E/Q 冷却 3 秒（20 秒冷却）；保护托马自己时不触发。
    party = _party(cons=1)
    battle_self = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal', incoming_damage=500),
            Wait(frames=60),
        ])],
    ))
    assert battle_self.completed
    assert not any(log.kind == 'cooldown' and log.details.get('reduced') for log in battle_self.logs)

    battle_teammate = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='yoimiya'),
            ActionCommand(action='normal', incoming_damage=500),
            ActionCommand(action='normal', incoming_damage=500),
            Wait(frames=60),
        ])],
    ))
    assert battle_teammate.completed
    reduced = [log for log in battle_teammate.logs if log.kind == 'cooldown' and log.details.get('reduced')]
    # 仅首次受击触发（skill 与 burst 各减一次，20 秒冷却期内第二次不触发）
    assert len(reduced) == 2
    assert {log.details['action'] for log in reduced} == {'skill', 'burst'}
    assert all(log.details['reduced'] == 180 for log in reduced)
    # 切人后 A1 层数重置，宵宫普攻触发炽火崩破后重新获得 1 层
    assert battle_teammate.final_state['characters'][str(THOMA_ID)]['a1_stacks'] >= 1


def test_state_json_roundtrip():
    state = ThomaState(burst_active=True, burst_level=13, skill_level=12, a1_stacks=3, shield_absorption=5000.0)
    restored = ThomaState.model_validate_json(state.model_dump_json())
    assert restored == state
