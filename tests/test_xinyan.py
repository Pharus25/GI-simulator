"""辛焱：数据校验、单段倍率、护盾等级、天赋、命座与按帧战斗验收测试。"""
import math
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.eula import cast_normal_attack as eula_cast_normal
from gi_simulator.skills.xinyan import (
    CHARACTER_ID,
    DEFINITION,
    burst_dot,
    burst_initial,
    cast_burst,
    cast_skill,
    charged_attack,
    charged_attack_final,
    normal_attack_1,
    skill_dot,
    skill_swing,
)


def _make_xinyan(*, cons: int = 0, ascension: int = 6, level: int = 90) -> PartyMember:
    return PartyMember(
        character=load_character('xinyan', level=level, ascension=ascension),
        constellation=cons,
    )


def test_registration_and_upstream_data():
    registration = character_registration('xinyan')
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers_and_talent_upgrades():
    # 10级普攻1段 151.3%，重击终结 222.8%？核对上游倍率 > 0 且元素、伤害类型正确
    n1 = normal_attack_1(level=10)
    ca_final = charged_attack_final(level=10)
    e_swing = skill_swing(level=10)
    e_dot = skill_dot(level=10)
    q_init = burst_initial(level=10)
    q_dot = burst_dot(level=10)

    assert math.isclose(n1.multiplier, 1.513, rel_tol=1e-4)
    assert n1.element == Element.NONE
    assert n1.damage_type == 'normal'

    assert ca_final.damage_type == 'charged'
    assert ca_final.element == Element.NONE

    assert math.isclose(e_swing.multiplier, 3.0528, rel_tol=1e-4)
    assert e_swing.element == Element.PYRO
    assert e_swing.damage_type == 'skill'

    assert math.isclose(e_dot.multiplier, 0.6048, rel_tol=1e-4)
    assert e_dot.element == Element.PYRO
    assert e_dot.damage_type == 'skill'

    assert math.isclose(q_init.multiplier, 6.1344, rel_tol=1e-4)
    assert q_init.element == Element.NONE
    assert q_init.damage_type == 'burst'

    assert math.isclose(q_dot.multiplier, 0.72, rel_tol=1e-4)
    assert q_dot.element == Element.PYRO
    assert q_dot.damage_type == 'burst'

    # C3 提升战技等级 3 级（10 -> 13），C5 提升爆发等级 3 级（10 -> 13）
    xinyan_c0 = _make_xinyan(cons=0)
    xinyan_c3 = _make_xinyan(cons=3)
    xinyan_c5 = _make_xinyan(cons=5)

    res_e0 = calculate_action(ActionRequest(party=[xinyan_c0], caster_index=0, active_index=0, action=cast_skill()))
    res_e3 = calculate_action(ActionRequest(party=[xinyan_c3], caster_index=0, active_index=0, action=cast_skill()))
    assert res_e3.damages[0].expected > res_e0.damages[0].expected

    res_q0 = calculate_action(ActionRequest(party=[xinyan_c0], caster_index=0, active_index=0, action=cast_burst()))
    res_q5 = calculate_action(ActionRequest(party=[xinyan_c5], caster_index=0, active_index=0, action=cast_burst()))
    assert res_q5.damages[0].expected > res_q0.damages[0].expected


def test_skill_shield_levels_and_a1():
    # 0 破：hits=1 -> 1级；hits=2 -> 2级；hits=3 -> 3级
    # 1 破：hits=0 -> 1级；hits=1 -> 2级；hits=2 -> 3级
    x_a0 = _make_xinyan(ascension=0, level=20)
    x_a1 = _make_xinyan(ascension=1, level=20)

    def_a0 = resolve_member_stats(ActionRequest(party=[x_a0], caster_index=0, active_index=0, action=cast_skill()), 0)['defense']
    # 10级 1级护盾: 1.87272 * DEF + 1101.2996; 2级护盾: 2.2032 * DEF + 1295.6465; 3级护盾: 2.592 * DEF + 1524.29
    exp_lvl1_a0 = 1.87272 * def_a0 + 1101.2996
    exp_lvl2_a0 = 2.2032 * def_a0 + 1295.6465

    req_a0 = ActionRequest(party=[x_a0], caster_index=0, active_index=0, action=cast_skill(hits=1))
    res_a0_h1 = calculate_action(req_a0)
    after_a0 = apply_action_result(req_a0, res_a0_h1)
    assert after_a0.character_states[CHARACTER_ID].shield_level == 1
    assert not res_a0_h1.periodic_effects

    req_a1_h1 = ActionRequest(party=[x_a1], caster_index=0, active_index=0, action=cast_skill(hits=1))
    res_a1_h1 = calculate_action(req_a1_h1)
    after_a1_h1 = apply_action_result(req_a1_h1, res_a1_h1)
    assert after_a1_h1.character_states[CHARACTER_ID].shield_level == 2
    assert not res_a1_h1.periodic_effects

    req_a1_h2 = ActionRequest(party=[x_a1], caster_index=0, active_index=0, action=cast_skill(hits=2))
    res_a1_h2 = calculate_action(req_a1_h2)
    after_a1_h2 = apply_action_result(req_a1_h2, res_a1_h2)
    assert after_a1_h2.character_states[CHARACTER_ID].shield_level == 3
    assert len(res_a1_h2.periodic_effects) == 1
    assert res_a1_h2.periodic_effects[0].effect_id == 'xinyan.shield_dot'

    # 护盾吸收量按帧战斗验证：0破 hits=1 为 1 级，1破 hits=1 为 2 级，1破 hits=2 为 3 级
    def_a0 = resolve_member_stats(ActionRequest(party=[x_a0], caster_index=0, active_index=0, action=cast_skill()), 0)['defense']
    def_a1 = resolve_member_stats(ActionRequest(party=[x_a1], caster_index=0, active_index=0, action=cast_skill()), 0)['defense']
    exp_lvl1_a0 = 1.87272 * def_a0 + 1101.2996
    exp_lvl2_a1 = 2.2032 * def_a1 + 1295.6465
    exp_lvl3_a1 = 2.592 * def_a1 + 1524.29

    def _run_shield_battle(member, action_str):
        b = simulate_battle(BattleRequest(party=[member], rotations=[Rotation(steps=[ActionCommand(actor='xinyan', action=action_str), Wait(frames=40)])]))
        shield_logs = [log for log in b.logs if log.kind == 'shield']
        assert len(shield_logs) == 1
        return shield_logs[0].details['absorption']

    assert math.isclose(_run_shield_battle(x_a0, 'skill[hits=1]'), exp_lvl1_a0, rel_tol=1e-4)
    assert math.isclose(_run_shield_battle(x_a1, 'skill[hits=1]'), exp_lvl2_a1, rel_tol=1e-4)
    assert math.isclose(_run_shield_battle(x_a1, 'skill[hits=2]'), exp_lvl3_a1, rel_tol=1e-4)

    with pytest.raises(ValueError):
        cast_skill(hits=-1)


def test_a4_physical_damage_bonus_for_active_character():
    xinyan = _make_xinyan(cons=0, ascension=4, level=70)
    eula = PartyMember(character=load_character('eula', level=90, ascension=6))
    req_base = ActionRequest(party=[xinyan, eula], caster_index=1, active_index=1, action=eula_cast_normal(1))
    base_phys = calculate_action(req_base).damages[0].expected

    # 辛焱施放战技获得护盾，随后优菈在前台享受突破四 15% 物理伤害加成
    req_e = ActionRequest(party=[xinyan, eula], caster_index=0, active_index=0, action=cast_skill(hits=1))
    res_e = calculate_action(req_e)
    after_e = apply_action_result(req_e, res_e)
    req_shielded = after_e.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': eula_cast_normal(1)})
    buffed_phys = calculate_action(req_shielded).damages[0].expected

    # 护盾前后面板无其他变化，物理伤害区从 1.0 变为 1.15
    assert math.isclose(buffed_phys / base_phys, 1.15, rel_tol=1e-5)


def test_constellations_c2_c4_c6():
    # C2：爆发物理暴击率 +100%（面板 5% 暴击率也能必定暴击），且形成 3 级护盾和 2 次额外脉冲
    x_c2 = _make_xinyan(cons=2)
    req_q = ActionRequest(party=[x_c2], caster_index=0, active_index=0, action=cast_burst())
    res_q = calculate_action(req_q)
    assert math.isclose(res_q.damages[0].expected, res_q.damages[0].critical, rel_tol=1e-6)
    assert apply_action_result(req_q, res_q).character_states[CHARACTER_ID].shield_level == 3
    assert len(res_q.followups) == 2

    # C4：战技挥舞使敌人物理抗性降低 15%（敌人默认 10% 抗性 -> -5% 抗性，抗性乘区从 0.9 变为 1.025）
    x_c4 = _make_xinyan(cons=4)
    req_e4 = ActionRequest(party=[x_c4], caster_index=0, active_index=0, action=cast_skill(hits=0))
    res_e4 = calculate_action(req_e4)
    assert any(
        eff.target == 'enemy' and math.isclose(eff.buff.elemental_resistance_shred.get(Element.NONE, 0.0), 0.15, rel_tol=1e-6)
        for eff in res_e4.applied_effects
    )

    # C6：重击基于当前防御力的 50% 获得攻击力加成，普攻不获得
    x_c5 = _make_xinyan(cons=5)
    x_c6 = _make_xinyan(cons=6)
    req_c5_n1 = ActionRequest(party=[x_c5], caster_index=0, active_index=0, action=DEFINITION.action('normal_attack_1', 10))
    req_c6_n1 = ActionRequest(party=[x_c6], caster_index=0, active_index=0, action=DEFINITION.action('normal_attack_1', 10))

    # 普攻1段伤害在 C5 和 C6 之间应完全相等
    n1_c5 = calculate_action(req_c5_n1).damages[0].expected
    n1_c6 = calculate_action(req_c6_n1).damages[0].expected
    assert math.isclose(n1_c5, n1_c6, rel_tol=1e-6)

    # 重击伤害在 C6 下按防御力 50% 增加攻击力
    req_ca5 = ActionRequest(party=[x_c5], caster_index=0, active_index=0, action=DEFINITION.action('charged_attack', 10))
    req_ca6 = ActionRequest(party=[x_c6], caster_index=0, active_index=0, action=DEFINITION.action('charged_attack', 10))
    stats_c6 = resolve_member_stats(req_ca6, 0)
    ca_c5 = calculate_action(req_ca5).damages[0].expected
    ca_c6 = calculate_action(req_ca6).damages[0].expected
    expected_ratio = (stats_c6['attack'] + 0.5 * stats_c6['defense']) / stats_c6['attack']
    assert math.isclose(ca_c6 / ca_c5, expected_ratio, rel_tol=1e-5)


def test_battle_timeline_c1_speed_particles_and_dots():
    x_c0 = _make_xinyan(cons=0)
    x_c6 = _make_xinyan(cons=6)

    # 1. C0 战技产 4 颗火球 + 爆发 7 次持续伤害
    res0 = simulate_battle(
        BattleRequest(
            party=[x_c0],
            equipment_states={'xinyan': {'energy': 60}},
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='xinyan', action='skill'),
                        ActionCommand(actor='xinyan', action='burst'),
                        Wait(frames=180),
                    ]
                )
            ],
        )
    )
    assert res0.error is None
    riff_dots = [log for log in res0.logs if log.kind == 'damage' and log.details.get('action') == 'riff_dot']
    assert len(riff_dots) == 7
    eq = res0.final_state['equipment']
    energy = eq.get(CHARACTER_ID, eq.get(str(CHARACTER_ID)))['energy']
    assert math.isclose(energy, 12.0, rel_tol=1e-4)

    # 2. C6 爆发：第 43 帧形成 3 级护盾，额外触发 2 次脉冲 + 5 次周期火伤（共 7 次 skill_dot）
    res6 = simulate_battle(
        BattleRequest(
            party=[x_c6],
            equipment_states={'xinyan': {'energy': 60}},
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='xinyan', action='burst'),
                        Wait(frames=800),
                    ]
                )
            ],
        )
    )
    assert res6.error is None
    shield_dots = [
        log for log in res6.logs
        if log.kind == 'damage' and log.details.get('action') in ('shield_dot', 'c2_pulse')
    ]
    assert len(shield_dots) == 7
    assert [log.frame for log in shield_dots] == [65, 83, 164, 284, 404, 524, 644]

    # 3. C1 暴击攻速（将面板暴击设为 100% 保证首段暴击）：对比 C0 与 C1 四段普攻总帧数
    x_c0_crit = x_c0.model_copy(update={'buffs': [Buff(name='满暴击测试', crit_rate=100.0)]})
    x_c1_crit = _make_xinyan(cons=1).model_copy(update={'buffs': [Buff(name='满暴击测试', crit_rate=100.0)]})

    def _run_4na(member):
        return simulate_battle(
            BattleRequest(
                party=[member],
                damage_mode='sampled',
                seed=1,
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(actor='xinyan', action='normal'),
                            ActionCommand(actor='xinyan', action='normal'),
                            ActionCommand(actor='xinyan', action='normal'),
                            ActionCommand(actor='xinyan', action='normal'),
                        ]
                    )
                ],
            )
        )

    b0 = _run_4na(x_c0_crit)
    b1 = _run_4na(x_c1_crit)
    assert b1.duration_frames < b0.duration_frames


def test_xinyan_elemental_application_sequence():
    # 1. 爆发 7 跳火伤共用标准 2.5s/3hit ICD：第 1、4、7 跳（第 57、108、159 帧）附着 1U 火，第 2/3/5/6 跳不附着
    x_c0 = _make_xinyan(cons=0)
    res_q = simulate_battle(
        BattleRequest(
            party=[x_c0],
            equipment_states={'xinyan': {'energy': 60}},
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='xinyan', action='burst'),
                        Wait(frames=180),
                    ]
                )
            ],
        )
    )
    assert res_q.error is None
    q_auras = [log.frame for log in res_q.logs if log.kind == 'aura']
    assert q_auras == [57, 108, 159]

    # 2. C2 爆发的 3 级护盾脉冲（65/83 帧）与周期火伤（164/284/... 帧）无 ICD，每次均附着 1U 火
    x_c2 = _make_xinyan(cons=2)
    res_c2 = simulate_battle(
        BattleRequest(
            party=[x_c2],
            equipment_states={'xinyan': {'energy': 60}},
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='xinyan', action='burst'),
                        Wait(frames=300),
                    ]
                )
            ],
        )
    )
    assert res_c2.error is None
    c2_auras = [log.frame for log in res_c2.logs if log.kind == 'aura']
    # 爆发第 1/4/7 跳 (57, 108, 159) + C2 脉冲 (65, 83) + 周期火伤第 1/2 跳 (164, 284)
    assert c2_auras == [57, 65, 83, 108, 159, 164, 284]
