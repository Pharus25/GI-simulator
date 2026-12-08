"""北斗（beidou）的数据校验、显式动作与按帧战斗测试。"""
import copy
import json
import math
from pathlib import Path

import pytest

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
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import AppliedEffect
from gi_simulator.models.events import ShieldEvent
from gi_simulator.models.health import HealthState
from gi_simulator.skills.beidou import (
    CHARACTER_ID,
    DEFINITION,
    BeidouState,
    burst_initial,
    c4_electro,
    cast_burst,
    cast_lightning,
    cast_normal_attack,
    cast_skill,
    charged_attack,
    charged_attack_final,
    high_plunge,
    lightning,
    low_plunge,
    normal_attack_1,
    plunge_collision,
    skill_base,
    skill_damage,
)
from gi_simulator.skills.beidou.definition import C1_SHIELD_KEY, SKILL_SHIELD_KEY
from gi_simulator.skills.beidou.mechanics import build_effects
from gi_simulator.skills.beidou.validation import validate_data


def _beidou(cons: int = 0, ascension: int = 6, weapon: str | None = None, sets: dict | None = None) -> PartyMember:
    return PartyMember(
        character=load_character("beidou", level=90, ascension=ascension),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands="attack_percent", goblet="electro_damage_bonus", circlet="crit_rate"),
            substats={"crit_rate": 100.0},
            sets=sets or {},
        ),
    )


def test_data_validation():
    validate_data(genshindb_directory())


def test_data_validation_detects_changed_params(tmp_path):
    src = genshindb_directory()
    for rel in (
        "ChineseSimplified/talents/beidou.json",
        "ChineseSimplified/constellations/beidou.json",
        "stats/talents.json",
    ):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((src / rel).read_text(encoding="utf-8"), encoding="utf-8")

    talents_path = tmp_path / "stats/talents.json"
    data = json.loads(talents_path.read_text(encoding="utf-8"))
    mutated = copy.deepcopy(data)
    mutated["beidou"]["combat3"]["param6"] = [60] * 15
    talents_path.write_text(json.dumps(mutated), encoding="utf-8")
    with pytest.raises(ValueError, match="burst_energy"):
        validate_data(tmp_path)


def test_single_hits_and_constellation_levels():
    char = load_character("beidou", level=90, ascension=6)
    e0_c0 = calculate_damage(SimulationRequest(character=char, skill=skill_base(level=10), constellation=0))
    e0_c3 = calculate_damage(SimulationRequest(character=char, skill=skill_base(level=10), constellation=3))
    assert e0_c3.expected > e0_c0.expected

    q_c0 = calculate_damage(SimulationRequest(character=char, skill=burst_initial(level=10), constellation=0))
    q_c5 = calculate_damage(SimulationRequest(character=char, skill=burst_initial(level=10), constellation=5))
    assert q_c5.expected > q_c0.expected

    # counter=0/1/2 倍率严格等于 base + counter * bonus
    base_mult = DEFINITION.named_parameter("skill_base", 10)
    bonus_mult = DEFINITION.named_parameter("skill_hit_bonus", 10)
    d0 = calculate_damage(SimulationRequest(character=char, skill=skill_damage(counter=0, level=10)))
    d1 = calculate_damage(SimulationRequest(character=char, skill=skill_damage(counter=1, level=10)))
    d2 = calculate_damage(SimulationRequest(character=char, skill=skill_damage(counter=2, level=10)))
    assert math.isclose(d1.expected / d0.expected, (base_mult + bonus_mult) / base_mult, rel_tol=1e-9)
    assert math.isclose(d2.expected / d0.expected, (base_mult + 2 * bonus_mult) / base_mult, rel_tol=1e-9)

    # 其余单段入口可正常构造
    assert normal_attack_1(level=10).damage_type == "normal"
    assert charged_attack(level=10).damage_type == "charged"
    assert charged_attack_final(level=10).damage_type == "charged"
    assert plunge_collision(level=10).damage_type == "plunge"
    assert low_plunge(level=10).damage_type == "plunge"
    assert high_plunge(level=10).damage_type == "plunge"
    assert lightning(level=10).damage_type == "burst"
    assert c4_electro().damage_type is None


def test_skill_counter_shield_and_a4_explicit():
    member = _beidou(cons=0, ascension=6)
    req0 = ActionRequest(party=[member], caster_index=0, active_index=0, action=cast_skill(counter=0))
    res0 = calculate_action(req0)

    req2 = ActionRequest(party=[member], caster_index=0, active_index=0, action=cast_skill(counter=2))
    res2 = calculate_action(req2)

    base_mult = DEFINITION.named_parameter("skill_base", 10)
    bonus_mult = DEFINITION.named_parameter("skill_hit_bonus", 10)
    assert math.isclose(
        res2.damages[0].expected / res0.damages[0].expected,
        (base_mult + 2 * bonus_mult) / base_mult,
        rel_tol=1e-9,
    )

    # 护盾仅保护北斗自身（protects='target', target_id=CHARACTER_ID）
    eff0 = build_effects(req0.model_copy(deep=True))
    shields = [e for e in eff0.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields) == 1
    shd = shields[0]
    assert shd.key == SKILL_SHIELD_KEY
    assert shd.element == "electro"
    assert shd.protects == "target" and shd.target_id == CHARACTER_ID
    max_hp = resolve_member_stats(req0, 0)["hp"]
    expected_hp = DEFINITION.named_parameter("shield_hp_percent", 10) * max_hp + DEFINITION.named_parameter("shield_flat", 10)
    assert math.isclose(shd.absorption, expected_hp, rel_tol=1e-9)

    # 突破四：仅 counter=2 激活 15% 普攻/重击增伤
    after0 = apply_action_result(req0, res0)
    after2 = apply_action_result(req2, res2)
    assert after0.character_states[CHARACTER_ID].a4_active is False
    assert after2.character_states[CHARACTER_ID].a4_active is True

    na_without = calculate_action(after0.model_copy(update={"action": cast_normal_attack(1)}))
    na_with = calculate_action(after2.model_copy(update={"action": cast_normal_attack(1)}))
    assert math.isclose(na_with.damages[0].expected / na_without.damages[0].expected, 1.15, rel_tol=1e-9)

    # 突破四不影响战技伤害
    e_with = calculate_action(after2.model_copy(update={"action": cast_skill(counter=0)}))
    assert math.isclose(e_with.damages[0].expected, res0.damages[0].expected, rel_tol=1e-9)


def test_burst_c1_shield_c6_shred_and_explicit_lightning():
    beidou = _beidou(cons=6, ascension=6)
    sucrose = PartyMember(character=load_character("sucrose", level=90, ascension=6), constellation=0)

    # 未开启爆发时直接施放闪雷应报错
    with pytest.raises(ValueError, match="Stormbreaker"):
        calculate_action(ActionRequest(party=[beidou], caster_index=0, active_index=0, action=cast_lightning()))

    req_q = ActionRequest(party=[beidou, sucrose], caster_index=0, active_index=0, action=cast_burst())
    res_q = calculate_action(req_q)

    # 一命护盾：16% 生命值上限，保护当前场上角色
    eff_q = build_effects(req_q.model_copy(deep=True))
    shields = [e for e in eff_q.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields) == 1
    assert shields[0].key == C1_SHIELD_KEY
    assert shields[0].element == "electro"
    assert shields[0].protects == "active"
    max_hp = resolve_member_stats(req_q, 0)["hp"]
    assert math.isclose(shields[0].absorption, 0.16 * max_hp, rel_tol=1e-9)

    # 六命减抗（显式接口直接施加 15% 雷抗降低）
    assert any(e.effect_id == "beidou.c6_shred" for e in res_q.applied_effects)

    # 切到砂糖站场普攻，显式接口追加闪雷 FollowupAction
    after_q = apply_action_result(req_q, res_q)
    na_sucrose = after_q.model_copy(
        update={
            "caster_index": 1,
            "active_index": 1,
            "action": DEFINITION.action("normal_attack_1").model_copy(
                update={"character_key": "sucrose", "character_id": sucrose.character.id}
            ),
        }
    )
    res_na = calculate_action(na_sucrose)
    assert len(res_na.followups) == 1
    assert res_na.followups[0].skill.source.key == "lightning"
    followup_req = make_followup_request(apply_action_result(na_sucrose, res_na), res_na.followups[0])
    res_bolt = calculate_action(followup_req)
    assert res_bolt.damages[0].expected > 0


def test_burst_damage_reduction_and_c4_explicit():
    beidou = _beidou(cons=4, ascension=6)
    req_q = ActionRequest(party=[beidou], caster_index=0, active_index=0, action=cast_burst())
    res_q = calculate_action(req_q)
    after_q = apply_action_result(req_q, res_q)

    # 雷兽之盾减伤 + 四命在场受击激活
    hit_req = after_q.model_copy(update={"action": cast_normal_attack(1), "incoming_damage": 1000.0})
    hit_res = calculate_action(hit_req)
    expected_reduction = DEFINITION.named_parameter("burst_dmg_reduction", 10)
    assert math.isclose(hit_res.incoming_damage_multiplier, 1.0 - expected_reduction, rel_tol=1e-9)

    after_hit = apply_action_result(hit_req, hit_res)
    assert after_hit.character_states[CHARACTER_ID].c4_active is True

    # 受击后北斗普攻命中触发四命额外 20% 雷伤追击（无攻击类型）
    na_req = after_hit.model_copy(update={"action": cast_normal_attack(2)})
    na_res = calculate_action(na_req)
    c4_followups = [f for f in na_res.followups if f.skill.source and f.skill.source.key == "c4_electro"]
    assert len(c4_followups) == 1
    c4_res = calculate_action(make_followup_request(apply_action_result(na_req, na_res), c4_followups[0]))
    assert c4_res.damages[0].expected > 0


def test_state_json_roundtrip_and_invalid_actions():
    state = BeidouState(burst_active=True, burst_level=13, a4_active=True, c4_active=False)
    restored = BeidouState.model_validate_json(state.model_dump_json())
    assert restored == state

    with pytest.raises(ValueError, match="counter"):
        cast_skill(counter=3)
    with pytest.raises(ValueError, match="step"):
        cast_normal_attack(6)
    with pytest.raises(ValueError, match="Unsupported beidou action"):
        calculate_action(
            ActionRequest(
                party=[_beidou()],
                caster_index=0,
                active_index=0,
                action=DEFINITION.action("unknown_move"),
            )
        )


def test_battle_skill_particles_and_a4_attack_speed():
    # 对比 counter=0（2 颗微粒，无攻速）与 counter=2（4 颗微粒，+15% 攻速且首段即加速）
    def run(counter: int):
        party = [_beidou(cons=0, ascension=6)]
        steps = [
            ActionCommand(actor="beidou", action=f"skill[counter={counter}]"),
            ActionCommand(actor="beidou", action="normal"),
            ActionCommand(actor="beidou", action="normal"),
            ActionCommand(actor="beidou", action="normal"),
            Wait(frames=120),
        ]
        out = simulate_battle(
            BattleRequest(
                party=party,
                equipment_states={"beidou": {"energy": 0}},
                rotations=[Rotation(steps=steps)],
                log_mode="full",
            )
        )
        assert out.completed, out.error
        return out

    out0, out2 = run(0), run(2)
    p0 = [e.details["count"] for e in out0.logs if e.kind == "particles_spawn"]
    p2 = [e.details["count"] for e in out2.logs if e.kind == "particles_spawn"]
    assert p0 == [2] and p2 == [4]

    starts0 = [e.frame for e in out0.logs if e.kind == "action_start" and e.details["action"].startswith("normal_attack_")]
    starts2 = [e.frame for e in out2.logs if e.kind == "action_start" and e.details["action"].startswith("normal_attack_")]
    # gcsim 中突破四攻速是常驻 StatMod，首段普攻接二段就已经加速
    assert starts2[1] - starts2[0] < starts0[1] - starts0[0]
    assert starts2[2] - starts2[1] < starts0[2] - starts0[1]


def test_battle_burst_snapshot_icd_c6_timing_and_log_consistency():
    # 班尼特爆发提供攻击力，北斗在领域内开 Q（第 0 帧锁面板），随后等待领域消失并由队友普攻触发闪雷，
    # 闪雷应仍保持锁定时的班尼特攻击力；同时检验六命第 30 帧才生效（第 28 帧初段不吃减抗）。
    bennett = PartyMember(character=load_character("bennett", level=90, ascension=6), constellation=5, weapon=load_weapon("skywardblade"))
    beidou_c0 = _beidou(cons=0, ascension=6, weapon="wolfsgravestone")
    beidou_c6 = _beidou(cons=6, ascension=6, weapon="wolfsgravestone")
    sucrose = PartyMember(character=load_character("sucrose", level=90, ascension=6), constellation=0)

    def run_team(beidou_member, log_mode="full"):
        steps = [
            ActionCommand(actor="bennett", action="burst"),
            Swap(actor="beidou"),
            ActionCommand(actor="beidou", action="burst"),
            Swap(actor="sucrose"),
            ActionCommand(actor="sucrose", action="normal"),
            ActionCommand(actor="sucrose", action="normal"),
            Wait(frames=720),  # 班尼特领域（12 秒）已结束，但雷兽之盾（15 秒）仍在
            ActionCommand(actor="sucrose", action="normal"),
            Wait(frames=60),
        ]
        out = simulate_battle(
            BattleRequest(
                party=[bennett, beidou_member, sucrose],
                rotations=[Rotation(steps=steps)],
                damage_mode="expected",
                log_mode=log_mode,
            )
        )
        assert out.completed, out.error
        return out

    out_c0 = run_team(beidou_c0, "full")
    out_c0_nolog = run_team(beidou_c0, "none")
    assert math.isclose(out_c0.total_damage, out_c0_nolog.total_damage, rel_tol=1e-12)

    bolts = [e for e in out_c0.logs if e.kind == "damage" and e.actor == CHARACTER_ID and e.details.get("action") == "lightning"]
    assert len(bolts) == 2  # 前两次普攻在 1 秒 ICD 内只触发一次，720 帧后触发第二次
    assert math.isclose(bolts[0].details["amount"], bolts[1].details["amount"], rel_tol=1e-9)

    # C6 初段（第 28 帧）不吃六命减抗（第 30 帧开始），闪雷吃六命减抗
    out_c6 = run_team(beidou_c6, "full")
    q_init_c6 = next(e for e in out_c6.logs if e.kind == "damage" and e.actor == CHARACTER_ID and e.details.get("action") == "burst")
    c6_buff_frames = [e.frame for e in out_c6.logs if e.kind == "buff" and e.details.get("effect") == "beidou.c6_shred" and e.details.get("operation") == "refresh"]
    assert c6_buff_frames[0] == q_init_c6.details["cast_frame"] + 30
    assert q_init_c6.frame == q_init_c6.details["cast_frame"] + 28
    assert not any(b["name"] == "北斗祓幽孽" for b in q_init_c6.details["buff_usages"])
    bolts_c6 = [e for e in out_c6.logs if e.kind == "damage" and e.actor == CHARACTER_ID and e.details.get("action") == "lightning"]
    assert all(any(b["name"] == "北斗祓幽孽" for b in b_log.details["buff_usages"]) for b_log in bolts_c6)


def test_battle_c4_triggered_by_incoming_damage_and_delayed_1_frame():
    beidou = _beidou(cons=4, ascension=6)
    steps = [
        ActionCommand(actor="beidou", action="normal", incoming_damage=500.0),
        ActionCommand(actor="beidou", action="normal"),
        Wait(frames=30),
    ]
    out = simulate_battle(
        BattleRequest(
            party=[beidou],
            health_states={"beidou": HealthState(current=15000, maximum=15000)},
            rotations=[Rotation(steps=steps)],
            log_mode="full",
        )
    )
    assert out.completed, out.error
    n2_hit = next(e.frame for e in out.logs if e.kind == "damage" and e.details.get("action") == "normal_attack_2")
    c4_hits = [e for e in out.logs if e.kind == "damage" and e.details.get("action") == "c4_electro"]
    assert len(c4_hits) == 1
    assert c4_hits[0].frame == n2_hit + 1
