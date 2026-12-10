"""character lisa: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import LISA
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.data.upstream import read_json
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.lisa import actions as lisa


def test_registration_and_upstream_data():
    registration = character_registration("lisa")
    assert registration.character_id == LISA.character_id
    assert registration.energy_max == 80
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers_and_constellation_levels():
    talent = read_json("stats/talents.json", genshindb_directory())["lisa"]
    char = load_character("lisa", level=90, ascension=6)
    party_c0 = [PartyMember(character=char, constellation=0, talents={"normal": 10, "skill": 10, "burst": 10})]
    party_c3 = [PartyMember(character=char, constellation=3, talents={"normal": 10, "skill": 10, "burst": 10})]
    party_c5 = [PartyMember(character=char, constellation=5, talents={"normal": 10, "skill": 10, "burst": 10})]

    # 独立查表核对单段倍率（Skill.multiplier 内部保存小数比例）
    assert lisa.normal_attack_1(level=10).multiplier == pytest.approx(talent["combat1"]["param1"][9])
    assert lisa.skill_press(level=10).multiplier == pytest.approx(talent["combat2"]["param6"][9])
    assert lisa.skill_hold_3(level=10).multiplier == pytest.approx(talent["combat2"]["param4"][9])
    assert lisa.burst_initial().multiplier == pytest.approx(0.10)
    assert lisa.discharge_tick(level=10).multiplier == pytest.approx(talent["combat3"]["param1"][9])

    # 验证 C3 (+3 爆发) 与 C5 (+3 战技) 伤害提升与独立倍率比例一致
    res_q_c0 = calculate_action(ActionRequest(action=lisa.cast_discharge_tick(), party=party_c0))
    res_q_c3 = calculate_action(ActionRequest(action=lisa.cast_discharge_tick(), party=party_c3))
    ratio_q = talent["combat3"]["param1"][12] / talent["combat3"]["param1"][9]
    assert res_q_c3.damages[0].expected == pytest.approx(res_q_c0.damages[0].expected * ratio_q)

    res_e_c0 = calculate_action(ActionRequest(action=lisa.cast_skill(), party=party_c0))
    res_e_c5 = calculate_action(ActionRequest(action=lisa.cast_skill(), party=party_c5))
    ratio_e = talent["combat2"]["param6"][12] / talent["combat2"]["param6"][9]
    assert res_e_c5.damages[0].expected == pytest.approx(res_e_c0.damages[0].expected * ratio_e)


def test_conductive_stacks_a1_c1_c2_and_a4():
    char = load_character("lisa", level=90, ascension=6)
    party = [
        PartyMember(character=char, constellation=2, talents={"normal": 10, "skill": 10, "burst": 10}),
        PartyMember(character=load_character("fischl", level=90, ascension=6), constellation=0),
    ]
    req = ActionRequest(action=lisa.cast_skill(), party=party, caster_index=0, active_index=0)

    # 点按叠加 2 层 + 突破一重击叠加第 3 层（不超过 3 层）
    for _ in range(2):
        res = calculate_action(req)
        req = apply_action_result(req, res)
    assert req.character_states[LISA.character_id].conductive_stacks == 2

    req.action = lisa.DEFINITION.action("charged_attack")
    req.hit_contexts = [HitContext(hit=True)]
    res_ca = calculate_action(req)
    req = apply_action_result(req, res_ca)
    assert req.character_states[LISA.character_id].conductive_stacks == 3

    # 3 层长按战技：倍率等于 skill_hold_3，命中后清除引雷，触发 C1 回 2 能量，施加 C2 +25% 防御力
    req.action = lisa.cast_skill_hold()
    req.hit_contexts = [HitContext(hit=True)]
    res_hold = calculate_action(req)
    ratio_hold3 = talent_hold3_ratio = (
        lisa.skill_hold_3(level=10).multiplier / lisa.skill_hold_0(level=10).multiplier
    )
    res_hold0 = calculate_action(ActionRequest(action=lisa.cast_skill_hold(), party=party))
    assert res_hold.damages[0].expected == pytest.approx(res_hold0.damages[0].expected * ratio_hold3)
    assert any(e.amount == 2 and e.reason == "无限的电回路" for e in res_hold.energy_events)
    assert any(ae.effect_id == "lisa.c2" and ae.buff.defense_percent == pytest.approx(0.25) for ae in res_hold.applied_effects)
    req = apply_action_result(req, res_hold)
    assert req.character_states[LISA.character_id].conductive_stacks == 0

    # 爆发初始伤害不触发突破四降防；放电命中触发 -15% 防御力
    req.action = lisa.cast_burst()
    req.hit_contexts = [HitContext(hit=True)]
    res_burst = calculate_action(req)
    assert not any(ae.effect_id == "lisa.a4" for ae in res_burst.applied_effects)

    req.action = lisa.cast_discharge_tick()
    req.hit_contexts = [HitContext(hit=True)]
    res_tick = calculate_action(req)
    assert any(ae.effect_id == "lisa.a4" and ae.buff.defense_shred == pytest.approx(0.15) for ae in res_tick.applied_effects)


def test_battle_timings_c6_discharge_ticks_and_charge_windup():
    party = [
        PartyMember(character=load_character("fischl", level=90, ascension=6), constellation=0),
        PartyMember(character=load_character("lisa", level=90, ascension=6), constellation=6),
    ]
    # 1. 切入 6 命丽莎施加 3 层引雷 -> 长按战技（含 5 球=15 能量 + C1 24帧后回 2 能量，63+17=80 足够放爆发）-> 省前摇衔接重击 -> 爆发（30 次放电）
    result = simulate_battle(
        BattleRequest(
            party=party,
            equipment_states={"lisa": {"energy": 63}},
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor="lisa"),
                        ActionCommand(actor="lisa", action=lisa.cast_skill_hold()),
                        ActionCommand(actor="lisa", action="charged_attack"),
                        ActionCommand(actor="lisa", action=lisa.cast_burst()),
                        Wait(frames=1000),
                    ]
                )
            ],
        )
    )
    assert result.error is None
    dmg_logs = [log for log in result.logs if log.kind == "damage" and log.actor == LISA.character_id]
    hold3_logs = [log for log in dmg_logs if log.details.get("skill") == "苍雷 · 三层引雷长按伤害"]
    assert len(hold3_logs) == 1

    # 长按战技后衔接重击省去 14 帧前摇：长按在第 12 帧（切人）开始，transition_frames['charged']=138 帧后第 150 帧开始重击，70-14=56 帧后第 206 帧命中
    ca_logs = [log for log in dmg_logs if log.details.get("skill") == "指尖雷暴 · 重击伤害"]
    assert len(ca_logs) == 1
    assert ca_logs[0].frame == 12 + 138 + (70 - 14)

    # 爆发：1 次初始 + 30 次放电，首跳在爆发开始后 119 帧，末跳在 +989 帧
    tick_logs = [log for log in dmg_logs if log.details.get("skill") == "蔷薇的雷光 · 放电伤害"]
    assert len(tick_logs) == 30
    burst_start = 12 + 138 + (93 - 14)
    assert tick_logs[0].frame == burst_start + 119
    assert tick_logs[-1].frame == burst_start + 989
    # 第 2 跳开始吃到突破四 15% 减防，伤害高于第 1 跳
    assert tick_logs[1].details["expected"] > tick_logs[0].details["expected"]

    # 2. C1 + 产球：63 + 15 + 2 = 80，随后爆发消耗 80，结束能量 0
    assert result.final_state["equipment"][str(LISA.character_id)]["energy"] == pytest.approx(0.0)
