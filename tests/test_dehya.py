"""character dehya: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    HealthState,
    PartyMember,
    Rotation,
    SimulationRequest,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import ActionEffects, HitContext
from gi_simulator.catalog.characters import DEHYA
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.dehya import (
    DEFINITION,
    DehyaState,
    cast_burst,
    cast_skill,
    flame_manes_fist,
    incineration_drive,
    skill_field,
    skill_initial,
)
from gi_simulator.skills.dehya.mechanics import mitigate_damage, trigger_a4_heal


def _dehya_member(*, constellation: int = 0, ascension: int = 6) -> PartyMember:
    return PartyMember(
        character=load_character('dehya', level=90, ascension=ascension),
        constellation=constellation,
    )


def test_registration_and_upstream_data():
    registration = character_registration('dehya')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 70
    assert registration.constellation_id == 7901


def test_dual_scaling_and_c1_flat_damage():
    c0_member = _dehya_member(constellation=0)
    c1_member = _dehya_member(constellation=1)

    req_c0 = ActionRequest(
        party=[c0_member],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('skill_field', 10),
    )
    res_c0 = calculate_action(req_c0)
    stats_c0 = resolve_member_stats(req_c0, 0)
    hp_ratio = DEFINITION.named_parameter('skill_field_hp', 10)
    atk_only = calculate_damage(
        SimulationRequest(character=c0_member.character, skill=skill_field(level=10), constellation=0)
    )
    manual_c0 = calculate_damage(
        SimulationRequest(
            character=c0_member.character,
            skill=skill_field(level=10),
            constellation=0,
            additive_base_damage=stats_c0['hp'] * hp_ratio,
        )
    )
    assert res_c0.damages[0].expected == pytest.approx(manual_c0.expected)
    assert res_c0.damages[0].expected > atk_only.expected

    req_c1 = ActionRequest(
        party=[c1_member],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('flame_manes_fist', 10),
    )
    res_c1 = calculate_action(req_c1)
    stats_c1 = resolve_member_stats(req_c1, 0)
    assert stats_c1['hp'] > stats_c0['hp']
    burst_hp_ratio = DEFINITION.named_parameter('burst_punch_hp', 10)
    manual_c1 = calculate_damage(
        SimulationRequest(
            character=c1_member.character,
            skill=flame_manes_fist(level=10),
            constellation=1,
            buffs=[Buff(name='c1_hp', hp_percent=20)],
            additive_base_damage=stats_c1['hp'] * (burst_hp_ratio + 0.06),
        )
    )
    assert res_c1.damages[0].expected == pytest.approx(manual_c1.expected)


def test_skill_field_recast_and_c2_damage_buff():
    dehya = _dehya_member(constellation=2)
    req_e = ActionRequest(party=[dehya], caster_index=0, active_index=0, action=cast_skill(level=10))
    res_e = calculate_action(req_e)
    req_after_e = apply_action_result(req_e, res_e)
    state_after_e = req_after_e.character_states[DEHYA.character_id]
    assert state_after_e.field_active is True
    assert state_after_e.has_recast_skill is False

    # 普攻命中触发领域协同攻击追击
    req_na = req_after_e.model_copy(update={'action': DEFINITION.action('normal_attack_1', 10)})
    res_na = calculate_action(req_na)
    assert len(res_na.followups) == 1
    assert res_na.followups[0].skill.source.key == 'skill_field'

    # 再次施放战技 -> 剑域炽焰，C2 延长领域 6 秒，并触发 A1 减伤
    req_recast = apply_action_result(req_na, res_na).model_copy(update={'action': cast_skill(level=10)})
    res_recast = calculate_action(req_recast)
    assert res_recast.damages[0].expected == pytest.approx(
        calculate_damage(
            SimulationRequest(
                character=dehya.character,
                skill=DEFINITION.damage('skill_recast', 10),
                constellation=2,
                buffs=[Buff(name='c1_hp', hp_percent=20)],
                additive_base_damage=resolve_member_stats(req_recast, 0)['hp'] * 0.036,
            )
        ).expected
    )
    req_after_recast = apply_action_result(req_recast, res_recast)
    state_after_recast = req_after_recast.character_states[DEHYA.character_id]
    assert state_after_recast.has_recast_skill is True
    assert state_after_recast.a1_reduction_active is True

    # C2 下次协同攻击 +50% 伤害加成并在命中后清除
    req_c2 = req_after_recast.model_copy(update={'action': DEFINITION.action('skill_field', 10)})
    req_c2.character_states[DEHYA.character_id].has_c2_damage_buff = True
    res_c2 = calculate_action(req_c2)
    req_no_c2 = req_after_recast.model_copy(update={'action': DEFINITION.action('skill_field', 10)})
    req_no_c2.character_states[DEHYA.character_id].has_c2_damage_buff = False
    res_no_c2 = calculate_action(req_no_c2)
    assert res_c2.damages[0].expected > res_no_c2.damages[0].expected
    assert apply_action_result(req_c2, res_c2).character_states[DEHYA.character_id].has_c2_damage_buff is False


def test_c4_c6_a4_and_redmanes_blood():
    dehya = _dehya_member(constellation=6)
    req = ActionRequest(
        party=[dehya],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('flame_manes_fist', 10),
        character_states={DEHYA.character_id: DehyaState(burst_active=True)},
        hit_contexts=[HitContext(hit=True, critical=True)],
    )
    res = calculate_action(req)
    assert any(e.amount == 1.5 for e in res.energy_events)
    assert len(res.healings) == 1
    req_next = apply_action_result(req, res)
    state_next = req_next.character_states[DEHYA.character_id]
    assert state_next.c6_stacks == 1
    assert state_next.c4_ready is False
    assert state_next.c6_ready is False

    # A4 低血量恢复与赤鬃之血消解
    max_hp = resolve_member_stats(req, 0)['hp']
    req_low = ActionRequest(
        party=[dehya],
        caster_index=0,
        active_index=0,
        action=cast_skill(level=10),
        health_states={DEHYA.character_id: HealthState(current=max_hp * 0.3, maximum=max_hp)},
        character_states={DEHYA.character_id: DehyaState(field_active=True)},
    )
    mitigated, remaining = mitigate_damage(req_low, 1000.0)
    assert mitigated == pytest.approx(1000.0 * DEFINITION.named_parameter('skill_mitigation', 10))
    assert remaining == pytest.approx(1000.0 - mitigated)

    effects = ActionEffects()
    assert trigger_a4_heal(req_low, effects) is True
    assert len(effects.healings) == 1
    assert trigger_a4_heal(req_low, effects) is False


def test_battle_field_burst_and_constellations():
    def run(cons: int, extra_normals: int):
        return simulate_battle(
            BattleRequest(
                party=[_dehya_member(constellation=cons)],
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(action='skill'),
                            ActionCommand(action='normal'),
                            ActionCommand(action='burst'),
                            *(ActionCommand(action='normal') for _ in range(9 + extra_normals)),
                            ActionCommand(action='skill'),
                            ActionCommand(action='skill'),
                            Wait(frames=180),
                        ]
                    )
                ],
                damage_mode='expected',
                log_mode='full',
                seed=7,
            )
        )

    res_c0 = run(0, 0)
    assert res_c0.completed is True
    assert res_c0.error is None
    assert res_c0.total_damage > 0
    # 确定性：相同种子结果一致
    assert run(0, 0).total_damage == pytest.approx(res_c0.total_damage)

    # C6 下暴击率拉满可延长至 15 拳
    res_c6 = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(
                    character=load_character('dehya', level=90, ascension=6),
                    constellation=6,
                    artifacts={'mode': 'totals', 'total_stats': {'crit_rate': 95.0}},
                )
            ],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        *(ActionCommand(action='normal') for _ in range(14)),
                        ActionCommand(action='skill'),
                        ActionCommand(action='skill'),
                        Wait(frames=120),
                    ]
                )
            ],
            damage_mode='expected',
            log_mode='attacks',
            seed=7,
        )
    )
    assert res_c6.completed is True
    fists = [
        log for log in res_c6.logs
        if log.kind == 'damage' and '炽鬃拳' in str(log.details.get('skill', ''))
    ]
    assert len(fists) == 15
    recasts = [
        log for log in res_c6.logs
        if log.kind == 'damage' and '剑域炽焰' in str(log.details.get('skill', ''))
    ]
    assert len(recasts) == 1


def test_battle_burst_dash_jump_cancel():
    # 1. 窗口内（dash 后立即 jump，间隔 7 帧 < 17 帧）：jump 转为焚落踢且爆发继续，结束后还有自动焚落踢（共 2 次）
    res_keep = simulate_battle(
        BattleRequest(
            party=[_dehya_member(constellation=0)],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        ActionCommand(action='dash'),
                        ActionCommand(action='jump'),
                        *(ActionCommand(action='normal') for _ in range(7)),
                        Wait(frames=120),
                    ]
                )
            ],
            damage_mode='expected',
            log_mode='attacks',
            seed=7,
        )
    )
    assert res_keep.completed is True
    assert res_keep.error is None
    kicks_keep = [
        log for log in res_keep.logs
        if log.kind == 'damage' and '焚落踢' in str(log.details.get('skill', ''))
    ]
    fists_keep = [
        log for log in res_keep.logs
        if log.kind == 'damage' and '炽鬃拳' in str(log.details.get('skill', ''))
    ]
    assert len(kicks_keep) == 2
    assert len(fists_keep) == 7

    # 2. 窗口外（dash 后等待 20 帧再 jump，超出 17 帧窗口）：jump 直接结束爆发并重放领域，后续 normal 为普攻
    res_cancel = simulate_battle(
        BattleRequest(
            party=[_dehya_member(constellation=0)],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        ActionCommand(action='dash'),
                        Wait(frames=20),
                        ActionCommand(action='jump'),
                        ActionCommand(action='normal'),
                        Wait(frames=60),
                    ]
                )
            ],
            damage_mode='expected',
            log_mode='attacks',
            seed=7,
        )
    )
    assert res_cancel.completed is True
    assert res_cancel.error is None
    kicks_cancel = [
        log for log in res_cancel.logs
        if log.kind == 'damage' and '焚落踢' in str(log.details.get('skill', ''))
    ]
    normals_cancel = [
        log for log in res_cancel.logs
        if log.kind == 'damage' and '拂金剑斗术' in str(log.details.get('skill', ''))
    ]
    fields_cancel = [
        log for log in res_cancel.logs
        if log.kind == 'damage' and '领域伤害' in str(log.details.get('skill', ''))
    ]
    assert len(kicks_cancel) == 0
    assert len(normals_cancel) == 1
    assert len(fields_cancel) >= 1
