"""重云（chongyun）的数据校验、显式动作与按帧战斗测试。"""
import copy
import json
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
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.models.actions import AppliedEffect, HitContext
from gi_simulator.skills.chongyun import (
    CHARACTER_ID,
    DEFINITION,
    ChongyunHitInputs,
    ChongyunInputs,
    ChongyunState,
    a4_blade,
    burst_blade,
    c1_blade,
    cast_a4_blade,
    cast_burst,
    cast_charged_attack,
    cast_normal_attack,
    cast_skill,
    charged_attack,
    charged_attack_final,
    expire_chongyun,
    high_plunge,
    low_plunge,
    normal_attack_1,
    plunge_collision,
    skill,
)
from gi_simulator.skills.chongyun.validation import validate_data


def _chongyun(cons: int = 0, ascension: int = 6, weapon: str | None = None, sets: dict | None = None) -> PartyMember:
    level = 20 if ascension == 0 else 90
    return PartyMember(
        character=load_character("chongyun", level=level, ascension=ascension),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands="attack_percent", goblet="cryo_damage_bonus", circlet="crit_rate"),
            substats={"crit_rate": 100.0},
            sets=sets or {},
        ),
    )


def _member(key: str, cons: int = 0, weapon: str | None = None, goblet: str = "cryo_damage_bonus") -> PartyMember:
    return PartyMember(
        character=load_character(key, level=90, ascension=6),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands="attack_percent", goblet=goblet, circlet="crit_rate"),
            substats={"crit_rate": 100.0},
        ),
    )


def test_data_validation():
    validate_data(genshindb_directory())


def test_data_validation_detects_changed_params(tmp_path):
    src = genshindb_directory()
    for rel in (
        "ChineseSimplified/talents/chongyun.json",
        "ChineseSimplified/constellations/chongyun.json",
        "stats/talents.json",
    ):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((src / rel).read_text(encoding="utf-8"), encoding="utf-8")

    talents_path = tmp_path / "stats/talents.json"
    data = json.loads(talents_path.read_text(encoding="utf-8"))
    mutated = copy.deepcopy(data)
    mutated["chongyun"]["combat3"]["param3"] = [60] * 15
    talents_path.write_text(json.dumps(mutated), encoding="utf-8")
    with pytest.raises(ValueError, match="burst_energy"):
        validate_data(tmp_path)


def test_single_hits_and_c3_burst_c5_skill_upgrades():
    char = load_character("chongyun", level=90, ascension=6)
    # C3 提升爆发等级，不提升战技等级
    q_c0 = calculate_damage(SimulationRequest(character=char, skill=burst_blade(level=10), constellation=0))
    q_c3 = calculate_damage(SimulationRequest(character=char, skill=burst_blade(level=10), constellation=3))
    e_c0 = calculate_damage(SimulationRequest(character=char, skill=skill(level=10), constellation=0))
    e_c3 = calculate_damage(SimulationRequest(character=char, skill=skill(level=10), constellation=3))
    e_c5 = calculate_damage(SimulationRequest(character=char, skill=skill(level=10), constellation=5))
    assert q_c3.expected > q_c0.expected
    assert math.isclose(e_c3.expected, e_c0.expected, rel_tol=1e-9)
    assert e_c5.expected > e_c0.expected

    # 追冰剑诀倍率等于 100% 战技倍率
    a4_c0 = calculate_damage(SimulationRequest(character=char, skill=a4_blade(level=10), constellation=0))
    assert math.isclose(a4_c0.expected, e_c0.expected, rel_tol=1e-9)

    # 一命冰刃无伤害类型、50% 攻击力冰伤
    blade = c1_blade()
    assert blade.damage_type is None
    assert blade.element == Element.CRYO
    assert math.isclose(blade.multiplier, 0.50, rel_tol=1e-9)

    # 其余单段入口可正常构造
    assert normal_attack_1(level=10).damage_type == "normal"
    assert charged_attack(level=10).damage_type == "charged"
    assert charged_attack_final(level=10).damage_type == "charged"
    assert plunge_collision(level=10).damage_type == "plunge"
    assert low_plunge(level=10).damage_type == "plunge"
    assert high_plunge(level=10).damage_type == "plunge"


def test_infusion_melee_only_and_priority_rules():
    chongyun = _chongyun(cons=0)
    xiangling = _member("xiangling")  # 长柄武器（近战）
    ganyu = _member("ganyu")  # 弓（非近战）
    bennett_c6 = _member("bennett", cons=6, goblet="pyro_damage_bonus")
    keqing = _member("keqing", goblet="electro_damage_bonus")

    # 1. 近战队友（香菱，冰伤杯 46.6%）在领域内获得冰附魔，弓角色（甘雨，冰伤杯 46.6%）不获得冰附魔
    req = ActionRequest(party=[chongyun, xiangling, ganyu], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    after_e = apply_action_result(req, res_e)
    assert after_e.character_states[CHARACTER_ID].field_active

    xl_hit = calculate_action(
        after_e.model_copy(
            update={
                "caster_index": 1,
                "active_index": 1,
                "action": DEFINITION.action("normal_attack_1").model_copy(
                    update={"character_key": "xiangling", "character_id": xiangling.character.id}
                ),
            }
        )
    )
    assert math.isclose(xl_hit.damages[0].breakdown.damage_bonus_multiplier, 1.466, abs_tol=1e-6)

    ganyu_hit = calculate_action(
        after_e.model_copy(
            update={
                "caster_index": 2,
                "active_index": 2,
                "action": DEFINITION.action("normal_attack_1").model_copy(
                    update={"character_key": "ganyu", "character_id": ganyu.character.id}
                ),
            }
        )
    )
    assert math.isclose(ganyu_hit.damages[0].breakdown.damage_bonus_multiplier, 1.0, abs_tol=1e-6)

    # 2. 班尼特六命火附魔优先级高于重云冰附魔（火伤杯 46.6% + 六命火伤 15% = 1.616）
    req_b = ActionRequest(party=[chongyun, bennett_c6], caster_index=0, active_index=0, action=cast_skill())
    req_b = apply_action_result(req_b, calculate_action(req_b))
    from gi_simulator.skills.bennett.actions import cast_burst as bennett_burst, cast_field_tick as bennett_tick
    req_b = apply_action_result(
        req_b.model_copy(update={"caster_index": 1, "active_index": 1, "action": bennett_burst()}),
        calculate_action(req_b.model_copy(update={"caster_index": 1, "active_index": 1, "action": bennett_burst()})),
    )
    req_b = apply_action_result(
        req_b.model_copy(update={"caster_index": 1, "active_index": 1, "action": bennett_tick()}),
        calculate_action(req_b.model_copy(update={"caster_index": 1, "active_index": 1, "action": bennett_tick()})),
    )
    bennett_na = calculate_action(
        req_b.model_copy(
            update={
                "caster_index": 1,
                "active_index": 1,
                "action": DEFINITION.action("normal_attack_1").model_copy(
                    update={"character_key": "bennett", "character_id": bennett_c6.character.id}
                ),
            }
        )
    )
    assert math.isclose(bennett_na.damages[0].breakdown.damage_bonus_multiplier, 1.616, abs_tol=1e-6)

    # 3. 重云冰附魔优先级高于刻晴雷附魔（刻晴带雷伤杯 46.6%，冰附魔时不吃雷伤杯 -> 1.0）
    from gi_simulator.skills.keqing.actions import cast_normal_attack as keqing_na, cast_skill as keqing_skill
    req_k = ActionRequest(party=[chongyun, keqing], caster_index=0, active_index=0, action=cast_skill())
    req_k = apply_action_result(req_k, calculate_action(req_k))
    for _ in range(2):
        step = req_k.model_copy(update={"caster_index": 1, "active_index": 1, "action": keqing_skill()})
        req_k = apply_action_result(step, calculate_action(step))
    keqing_hit = calculate_action(
        req_k.model_copy(update={"caster_index": 1, "active_index": 1, "action": keqing_na(1)})
    )
    assert math.isclose(keqing_hit.damages[0].breakdown.damage_bonus_multiplier, 1.0, abs_tol=1e-6)


def test_c1_a4_c4_and_c6_explicit_actions():
    cy = _chongyun(cons=6, ascension=6)
    req = ActionRequest(party=[cy], caster_index=0, active_index=0, action=cast_normal_attack(4))
    res_n4 = calculate_action(req)
    assert len(res_n4.damages) == 1
    assert len(res_n4.followups) == 3
    for followup in res_n4.followups:
        f_req = make_followup_request(apply_action_result(req, res_n4), followup)
        f_res = calculate_action(f_req)
        assert math.isclose(f_res.damages[0].breakdown.damage_bonus_multiplier, 1.466, abs_tol=1e-6)

    # C0 第四段不释放冰刃
    req_c0 = ActionRequest(party=[_chongyun(cons=0)], caster_index=0, active_index=0, action=cast_normal_attack(4))
    assert calculate_action(req_c0).followups == []

    # 追冰剑诀命中降低 10% 冰抗 8 秒
    res_a4 = calculate_action(ActionRequest(party=[cy], caster_index=0, active_index=0, action=cast_a4_blade()))
    shred_effects = [e for e in res_a4.applied_effects if e.effect_id == "chongyun.a4_shred"]
    assert len(shred_effects) == 1
    assert shred_effects[0].duration == 8.0
    assert math.isclose(shred_effects[0].buff.elemental_resistance_shred[Element.CRYO], 0.10, rel_tol=1e-9)

    # 四命：前台命中受冰影响敌人恢复 1 点能量并进入冷却，冷却后可再触发
    hit_cryo = [HitContext(hit=True, enemy_auras=("cryo",))]
    res_c4_1 = calculate_action(
        ActionRequest(party=[cy], caster_index=0, active_index=0, action=cast_normal_attack(1), hit_contexts=hit_cryo)
    )
    energy_events = [e for e in res_c4_1.energy_events if e.kind == "direct_energy"]
    assert len(energy_events) == 1 and math.isclose(energy_events[0].amount, 1.0)
    next_req = apply_action_result(
        ActionRequest(party=[cy], caster_index=0, active_index=0, action=cast_normal_attack(1), hit_contexts=hit_cryo),
        res_c4_1,
    )
    assert not next_req.character_states[CHARACTER_ID].c4_ready
    res_c4_cd = calculate_action(next_req.model_copy(update={"hit_contexts": hit_cryo}))
    assert [e for e in res_c4_cd.energy_events if e.kind == "direct_energy"] == []
    expired = expire_chongyun(next_req, "c4_icd")
    assert expired.character_states[CHARACTER_ID].c4_ready

    # 六命：4 柄灵刃 + enemy_lower_hp_ratio=True 增伤 15%
    q_c0 = calculate_action(ActionRequest(party=[_chongyun(cons=0)], caster_index=0, active_index=0, action=cast_burst()))
    assert len(q_c0.damages) == 3
    q_base = calculate_action(ActionRequest(party=[cy], caster_index=0, active_index=0, action=cast_burst()))
    q_low = calculate_action(
        ActionRequest(
            party=[cy],
            caster_index=0,
            active_index=0,
            action=cast_burst(),
            character_inputs={CHARACTER_ID: ChongyunInputs(enemy_lower_hp_ratio=True)},
        )
    )
    assert len(q_base.damages) == 4 and len(q_low.damages) == 4
    assert q_low.damages[0].expected > q_base.damages[0].expected


def test_battle_a1_speed_c2_cdr_c1_cancel_and_a4_snapshot():
    # 1. A1 +8% 攻速（近战在领域内普攻加速）与 C1 冰刃在 N4 第 53 帧 dash 取消后仍命中（53/58/63 帧）
    cy_c1 = _chongyun(cons=1, ascension=6, weapon="wolfsgravestone")
    cy_a0 = _chongyun(cons=1, ascension=0, weapon="wolfsgravestone")

    def run_na_seq(member):
        return simulate_battle(
            BattleRequest(
                party=[member],
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(actor="chongyun", action="skill"),
                            ActionCommand(actor="chongyun", action="normal"),
                            ActionCommand(actor="chongyun", action="normal"),
                            ActionCommand(actor="chongyun", action="normal"),
                            ActionCommand(actor="chongyun", action="normal"),
                            ActionCommand(actor="chongyun", action="dash"),
                            Wait(frames=680),
                        ]
                    )
                ],
                log_mode="full",
            )
        )

    out_a6 = run_na_seq(cy_c1)
    out_a0 = run_na_seq(cy_a0)
    assert out_a6.completed and out_a0.completed
    # A1 +8% 攻速使连段更早结束
    assert out_a6.duration_frames < out_a0.duration_frames
    # N4 53 帧 dash 取消后，3 道 C1 冰刃均正常命中且间隔 5 帧
    c1_frames = [log.frame for log in out_a6.logs if log.kind == "damage" and "冰之刃" in log.details["skill"]]
    assert len(c1_frames) == 3 and c1_frames[1] - c1_frames[0] == 5 and c1_frames[2] - c1_frames[1] == 5
    # A4 追冰剑诀于第 655 帧落地（A0 不触发）
    a4_frames = [log.frame for log in out_a6.logs if log.kind == "damage" and "追冰剑诀" in log.details["skill"]]
    assert a4_frames == [655]
    assert not any(log.kind == "damage" and "追冰剑诀" in log.details["skill"] for log in out_a0.logs)

    # 2. 二命冷却缩减 -15%（不限武器类型，法器角色砂糖在领域内同样享受 -15% 战技与爆发 CD）
    sucrose = _member("sucrose", goblet="anemo_damage_bonus")
    cy_c2 = _chongyun(cons=2)
    cy_c0 = _chongyun(cons=0)

    def run_cdr(cy_member):
        return simulate_battle(
            BattleRequest(
                party=[cy_member, sucrose],
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(actor="chongyun", action="skill"),
                            Swap(actor="sucrose"),
                            ActionCommand(actor="sucrose", action="burst"),
                            Wait(frames=1100),  # 砂糖爆发原 CD 1200 帧；有 C2 时 1200 * 0.85 = 1020 帧
                            ActionCommand(actor="sucrose", action="burst"),
                        ]
                    )
                ],
                equipment_states={"sucrose": {"energy": 80}},
            )
        )

    # 重置能量使第二次爆发能放（若能量不足也会先过冷却检查；这里直接给砂糖第二次爆发检查冷却日志）
    b_c2 = simulate_battle(
        BattleRequest(
            party=[cy_c2, sucrose],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="chongyun", action="skill"),
                        Swap(actor="sucrose"),
                        ActionCommand(actor="sucrose", action="burst"),
                        Wait(frames=10),
                    ]
                )
            ],
            log_mode="full",
        )
    )
    b_c0 = simulate_battle(
        BattleRequest(
            party=[cy_c0, sucrose],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="chongyun", action="skill"),
                        Swap(actor="sucrose"),
                        ActionCommand(actor="sucrose", action="burst"),
                        Wait(frames=10),
                    ]
                )
            ],
            log_mode="full",
        )
    )
    cd_c2 = next(l.details["ready_frame"] - l.frame for l in b_c2.logs if l.kind == "cooldown" and l.actor == sucrose.character.id)
    cd_c0 = next(l.details["ready_frame"] - l.frame for l in b_c0.logs if l.kind == "cooldown" and l.actor == sucrose.character.id)
    assert cd_c0 == 1200 and cd_c2 == 1020


def test_state_roundtrip_invalid_actions_and_log_invariance():
    state = ChongyunState(field_active=True, field_level=13, infused_members=[CHARACTER_ID], c4_ready=False)
    assert ChongyunState.model_validate_json(state.model_dump_json()) == state
    inputs = ChongyunInputs(enemy_lower_hp_ratio=True)
    assert ChongyunInputs.model_validate_json(inputs.model_dump_json()) == inputs
    hit_inputs = ChongyunHitInputs(c4_ready=False)
    assert ChongyunHitInputs.model_validate_json(hit_inputs.model_dump_json()) == hit_inputs

    with pytest.raises(ValueError, match="step"):
        cast_normal_attack(5)
    with pytest.raises(ValueError, match="Unsupported"):
        calculate_action(
            ActionRequest(
                party=[_chongyun()],
                caster_index=0,
                active_index=0,
                action=DEFINITION.action("unknown_action"),
            )
        )
    with pytest.raises(ValueError, match="Unknown"):
        expire_chongyun(ActionRequest(party=[_chongyun()], action=cast_skill()), "bad_key")

    # 开启/关闭日志结果一致、同种子确定性
    req = BattleRequest(
        party=[_chongyun(cons=6, weapon="wolfsgravestone")],
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(actor="chongyun", action="skill"),
                    ActionCommand(actor="chongyun", action="burst"),
                    ActionCommand(actor="chongyun", action="normal"),
                    ActionCommand(actor="chongyun", action="normal"),
                    ActionCommand(actor="chongyun", action="normal"),
                    ActionCommand(actor="chongyun", action="normal"),
                    Wait(frames=660),
                ]
            )
        ],
        seed=42,
    )
    r_full = simulate_battle(req.model_copy(update={"log_mode": "full"}))
    r_none = simulate_battle(req.model_copy(update={"log_mode": "none"}))
    assert r_full.completed and r_none.completed
    assert math.isclose(r_full.total_damage, r_none.total_damage, rel_tol=1e-12)
    assert r_full.duration_frames == r_none.duration_frames
    assert cast_charged_attack().key == "charged_attack"
