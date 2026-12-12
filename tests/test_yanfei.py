"""烟绯（yanfei）的数据校验、显式动作与按帧战斗测试。"""
import copy
import json
import math

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    HitContext,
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
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.yanfei import (
    CHARACTER_ID,
    DEFINITION,
    YanfeiInputs,
    YanfeiState,
    a4_blazing_eye,
    burst_damage,
    cast_burst,
    cast_charged_attack,
    cast_normal_attack,
    cast_skill,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    skill_damage,
)
from gi_simulator.skills.yanfei.definition import C4_SHIELD_DURATION, C4_SHIELD_HP_PERCENT, C4_SHIELD_KEY
from gi_simulator.skills.yanfei.mechanics import build_effects
from gi_simulator.skills.yanfei.validation import validate_data


def _yanfei(
    cons: int = 0,
    ascension: int = 6,
    weapon: str | None = None,
    crit_rate: float = 100.0,
) -> PartyMember:
    return PartyMember(
        character=load_character("yanfei", level=90, ascension=ascension),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands="attack_percent", goblet="pyro_damage_bonus", circlet="crit_damage"),
            substats={"crit_rate": crit_rate, "crit_damage": 60.0},
            sets={},
        ),
    )


def _zhongli() -> PartyMember:
    return PartyMember(character=load_character("zhongli", level=90, ascension=6))


def test_data_validation():
    validate_data(genshindb_directory())


def test_data_validation_detects_changed_params(tmp_path):
    src = genshindb_directory()
    for rel in (
        "ChineseSimplified/talents/yanfei.json",
        "ChineseSimplified/constellations/yanfei.json",
        "stats/talents.json",
    ):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((src / rel).read_text(encoding="utf-8"), encoding="utf-8")

    talents_path = tmp_path / "stats/talents.json"
    data = json.loads(talents_path.read_text(encoding="utf-8"))
    mutated = copy.deepcopy(data)
    mutated["yanfei"]["combat3"]["param6"] = [60] * 15
    talents_path.write_text(json.dumps(mutated), encoding="utf-8")
    with pytest.raises(ValueError, match="burst_energy"):
        validate_data(tmp_path)


def test_single_hits_and_constellation_levels():
    char = load_character("yanfei", level=90, ascension=6)
    n1 = calculate_damage(SimulationRequest(character=char, skill=normal_attack_1(level=10)))
    n2 = calculate_damage(SimulationRequest(character=char, skill=normal_attack_2(level=10)))
    n3 = calculate_damage(SimulationRequest(character=char, skill=normal_attack_3(level=10)))
    assert n3.expected > n1.expected > n2.expected > 0

    ca_damages = [
        calculate_damage(SimulationRequest(character=char, skill=charged_attack(s, level=10))).expected
        for s in range(5)
    ]
    assert ca_damages == sorted(ca_damages)
    assert len(set(ca_damages)) == 5

    # C3 战技 +3，C5 爆发 +3
    e_c0 = calculate_damage(SimulationRequest(character=char, skill=skill_damage(level=10), constellation=0))
    e_c3 = calculate_damage(SimulationRequest(character=char, skill=skill_damage(level=10), constellation=3))
    assert e_c3.expected > e_c0.expected

    q_c0 = calculate_damage(SimulationRequest(character=char, skill=burst_damage(level=10), constellation=0))
    q_c5 = calculate_damage(SimulationRequest(character=char, skill=burst_damage(level=10), constellation=5))
    assert q_c5.expected > q_c0.expected

    # 下落与突破四固定倍率
    assert calculate_damage(SimulationRequest(character=char, skill=plunge_collision(level=10))).expected > 0
    assert calculate_damage(SimulationRequest(character=char, skill=low_plunge(level=10))).expected > 0
    assert calculate_damage(SimulationRequest(character=char, skill=high_plunge(level=10))).expected > 0
    assert a4_blazing_eye().multiplier == pytest.approx(0.8)


def test_seals_a1_a4_and_burst_explicit_actions():
    yanfei = _yanfei(cons=0, ascension=6)
    req = ActionRequest(party=[yanfei, _zhongli()], caster_index=0, active_index=0, action=cast_normal_attack(1))
    snapshot_req = req.model_copy(deep=True)

    # 普攻命中叠加丹火印（上限 3）
    for _ in range(4):
        res = calculate_action(req)
        req = apply_action_result(req, res)
    assert req.character_states[CHARACTER_ID].seal_count == 3
    assert snapshot_req.character_states == {}  # 原请求不被修改

    # 重击消耗 3 枚丹火印，触发 A1（+15% 火伤）与 A4（暴击追加 80%）
    res_ca_nocrit = calculate_action(
        req.model_copy(update={"action": cast_charged_attack(), "hit_contexts": [HitContext(hit=True, critical=False)]})
    )
    assert len(res_ca_nocrit.followups) == 0
    res_ca = calculate_action(
        req.model_copy(update={"action": cast_charged_attack(), "hit_contexts": [HitContext(hit=True, critical=True)]})
    )
    stats = resolve_member_stats(req, 0)
    base_pyro_bonus = 0.24 + 0.466  # 90 级 6 破 24% 火伤 + 五星火伤杯 46.6%
    ca3_mult = DEFINITION.damage("charged_attack_3", 10).multiplier
    crit_rate = min(1.0, stats["crit_rate"])
    expected_ca3 = (
        stats["attack"]
        * ca3_mult
        * (1.0 + base_pyro_bonus + 0.15)
        * (1.0 + crit_rate * stats["crit_damage"])
        * (190 / (190 + 210))
        * 0.9
    )
    assert res_ca.damages[0].expected == pytest.approx(expected_ca3)
    assert res_ca.damages[0].critical == pytest.approx(expected_ca3)
    assert len(res_ca.followups) == 1
    assert res_ca.followups[0].skill.source.key == "a4_blazing_eye"

    req_after_ca = apply_action_result(req, res_ca)
    assert req_after_ca.character_states[CHARACTER_ID].seal_count == 0
    assert req_after_ca.character_states[CHARACTER_ID].a1_stacks == 3

    # 独立算式验证 A1 加成（再次重击消耗 0 枚时，旧 A1 被清除）
    followup_req = make_followup_request(req_after_ca, res_ca.followups[0])
    res_a4 = calculate_action(followup_req)
    assert res_a4.damages[0].expected > 0
    assert len(res_a4.followups) == 0  # A4 自身不会递归触发 A4

    res_ca0 = calculate_action(req_after_ca.model_copy(update={"action": cast_charged_attack()}))
    ca0_mult = DEFINITION.damage("charged_attack_0", 10).multiplier
    expected_ca0 = (
        stats["attack"]
        * ca0_mult
        * (1.0 + base_pyro_bonus)
        * (1.0 + crit_rate * stats["crit_damage"])
        * (190 / (190 + 210))
        * 0.9
    )
    assert res_ca0.damages[0].expected == pytest.approx(expected_ca0)
    assert apply_action_result(req_after_ca, res_ca0).character_states[CHARACTER_ID].a1_stacks == 0

    # 战技命中直接满层
    res_e = calculate_action(req_after_ca.model_copy(update={"action": cast_skill()}))
    assert apply_action_result(req_after_ca, res_e).character_states[CHARACTER_ID].seal_count == 3


def test_constellations_c2_c4_c6():
    # C6 上限 4 枚丹火印
    yanfei_c6 = _yanfei(cons=6)
    req_c6 = ActionRequest(party=[yanfei_c6], caster_index=0, active_index=0, action=cast_skill())
    req_c6 = apply_action_result(req_c6, calculate_action(req_c6))
    assert req_c6.character_states[CHARACTER_ID].seal_count == 4

    # C4 爆发护盾吸收量 = 最大生命值 * 45%
    eff_q = build_effects(req_c6.model_copy(update={"action": cast_burst()}))
    shields = [e for e in eff_q.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields) == 1
    max_hp = resolve_member_stats(req_c6, 0)["hp"]
    assert shields[0].key == C4_SHIELD_KEY
    assert shields[0].element == "pyro"
    assert shields[0].duration == pytest.approx(C4_SHIELD_DURATION)
    assert shields[0].absorption == pytest.approx(max_hp * C4_SHIELD_HP_PERCENT)

    # C2：敌人低于半血时重击暴击率 +20%
    yanfei_c2 = _yanfei(cons=2, crit_rate=50.0)
    req_c2 = ActionRequest(party=[yanfei_c2], caster_index=0, active_index=0, action=cast_charged_attack())
    res_full = calculate_action(req_c2)
    res_low = calculate_action(
        req_c2.model_copy(update={"character_inputs": {CHARACTER_ID: YanfeiInputs(enemy_below_half_hp=True)}})
    )
    # 独立算式：暴击期望提高 20% * 暴伤
    stats = resolve_member_stats(req_c2, 0)
    crit_dmg = stats["crit_damage"]
    ratio = (1 + (stats["crit_rate"] + 0.20) * crit_dmg) / (1 + stats["crit_rate"] * crit_dmg)
    assert math.isclose(res_low.damages[0].expected / res_full.damages[0].expected, ratio, rel_tol=1e-6)


def test_battle_windup_travel_burst_seals_and_exit_clear():
    yanfei = _yanfei(cons=6, weapon="lostprayertothesacredwinds")
    zhongli = _zhongli()

    # 1. 开场直接重击（windup=0，第 63 帧命中）vs 战技接重击（windup=16，47 帧后命中）
    # 2. 爆发后等待，每 60 帧补印；切人退场立即清除丹火印与「灼灼」
    result = simulate_battle(
        BattleRequest(
            party=[yanfei, zhongli],
            equipment_states={"yanfei": {"energy": 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="yanfei", action="charged_attack"),
                        ActionCommand(actor="yanfei", action="skill"),
                        ActionCommand(actor="yanfei", action="charged_attack"),
                        ActionCommand(actor="yanfei", action="normal[travel=15]"),
                        ActionCommand(actor="yanfei", action="burst"),
                        Wait(frames=190),
                        ActionCommand(actor="yanfei", action="charged_attack"),
                        Swap(actor="zhongli"),
                        ActionCommand(actor="zhongli", action="normal"),
                        Swap(actor="yanfei"),
                        ActionCommand(actor="yanfei", action="charged_attack"),
                    ]
                )
            ],
        )
    )
    assert result.error is None
    dmg_logs = [log for log in result.logs if log.kind == "damage"]
    # 首段重击第 63 帧命中，第 73 帧触发 A4
    assert dmg_logs[0].frame == 63
    # 战技第 63 帧开始、第 95 帧命中，第 98 帧衔接重击 -> 98 + 47 = 145 帧命中（4 枚丹火印）
    assert dmg_logs[2].frame == 95
    assert dmg_logs[3].frame == 145
    assert "4 枚" in dmg_logs[3].details["skill"]

    # 退场后切回，丹火印已被清除，最后一击重击为 0 枚丹火印且不带灼灼增伤
    last_ca = [log for log in dmg_logs if "重击伤害" in log.details["skill"]][-1]
    assert "0 枚" in last_ca.details["skill"]
    assert not any("灼灼" in (u["name"] if isinstance(u, dict) else u.name) for u in last_ca.details.get("buff_usages", []))

    # 状态 JSON 往返
    state = YanfeiState(seal_count=4, a1_stacks=3, burst_active=True, burst_level=13)
    assert YanfeiState.model_validate_json(state.model_dump_json()) == state
    # 不支持动作报错
    with pytest.raises(ValueError, match="Unsupported yanfei action"):
        build_effects(ActionRequest(party=[yanfei], caster_index=0, active_index=0, action=cast_skill().model_copy(update={"key": "unknown"})))
