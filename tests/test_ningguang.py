"""凝光机制与按帧战斗验收测试。"""
import json
from pathlib import Path

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.ningguang import (
    CHARACTER_ID,
    NingguangState,
    cast_burst,
    cast_charged_attack,
    cast_normal_attack,
    cast_skill,
)


def _upstream_param(combat: str, param: str, level: int) -> float:
    directory = genshindb_directory()
    data = json.loads((Path(directory) / "ChineseSimplified" / "talents" / "ningguang.json").read_text(encoding="utf-8"))
    return float(data[combat]["attributes"]["parameters"][param][level - 1]) * 100.0


def test_registration_and_upstream_data():
    registration = character_registration("ningguang")
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 40


def test_single_component_multipliers_and_talent_upgrades():
    ning = PartyMember(character=load_character("ningguang", level=90, ascension=6), constellation=0)
    ning_c3 = PartyMember(character=load_character("ningguang", level=90, ascension=6), constellation=3)
    ning_c5 = PartyMember(character=load_character("ningguang", level=90, ascension=6), constellation=5)

    # 普攻：每次发射 2 枚普通攻击宝石
    req_na = ActionRequest(party=[ning], caster_index=0, active_index=0, action=cast_normal_attack())
    res_na = calculate_action(req_na)
    assert len(res_na.damages) == 2
    stats = resolve_member_stats(req_na, 0)
    expected_na_mult = 0.504
    assert res_na.damages[0].breakdown.skill_multiplier == pytest.approx(expected_na_mult)
    # 90级角色对110级默认敌人（10%岩抗，防御区 190/400）；凝光突破岩伤 24%
    assert res_na.damages[0].expected == pytest.approx(
        stats["attack"]
        * expected_na_mult
        * 1.24
        * (190 / (190 + 210))
        * 0.9
        * (1.0 + stats["crit_rate"] * stats["crit_damage"]),
        rel=1e-5,
    )

    # C3 爆发 +3 级（10 -> 13），C5 战技 +3 级（10 -> 13）
    res_e_c0 = calculate_action(ActionRequest(party=[ning], caster_index=0, active_index=0, action=cast_skill()))
    res_e_c5 = calculate_action(ActionRequest(party=[ning_c5], caster_index=0, active_index=0, action=cast_skill()))
    assert res_e_c0.damages[0].breakdown.skill_multiplier == pytest.approx(4.1472)
    assert res_e_c5.damages[0].breakdown.skill_multiplier == pytest.approx(4.896)

    res_q_c0 = calculate_action(ActionRequest(party=[ning], caster_index=0, active_index=0, action=cast_burst()))
    res_q_c3 = calculate_action(ActionRequest(party=[ning_c3], caster_index=0, active_index=0, action=cast_burst()))
    assert len(res_q_c0.damages) == 6
    assert res_q_c0.damages[0].breakdown.skill_multiplier == pytest.approx(1.56528)
    assert res_q_c3.damages[0].breakdown.skill_multiplier == pytest.approx(1.8479)


def test_star_jades_and_c6_explicit_flow():
    ning_c0 = PartyMember(character=load_character("ningguang", level=90, ascension=6), constellation=0)
    req = ActionRequest(party=[ning_c0], caster_index=0, active_index=0, action=cast_normal_attack())
    # 连续 4 次普攻：每次只赋予 1 枚星璇，上限 3 枚
    for expected_jades in (1, 2, 3, 3):
        res = calculate_action(req)
        req = apply_action_result(req, res)
        assert req.character_states[CHARACTER_ID].star_jades == expected_jades

    # 重击发射 1 主宝石 + 3 星璇（星璇伤害类型为 charged）
    res_ca = calculate_action(req.model_copy(update={"action": cast_charged_attack()}))
    assert len(res_ca.damages) == 4
    assert res_ca.damages[0].breakdown.skill_multiplier == pytest.approx(3.13344)
    assert res_ca.damages[1].breakdown.skill_multiplier == pytest.approx(0.8928)
    req = apply_action_result(req, res_ca)
    assert req.character_states[CHARACTER_ID].star_jades == 0

    # C6 爆发获得 7 枚星璇，再普攻不重置回 3 枚
    ning_c6 = PartyMember(character=load_character("ningguang", level=90, ascension=6), constellation=6)
    req_c6 = ActionRequest(party=[ning_c6], caster_index=0, active_index=0, action=cast_burst())
    req_c6 = apply_action_result(req_c6, calculate_action(req_c6))
    assert req_c6.character_states[CHARACTER_ID].star_jades == 7

    req_c6 = apply_action_result(
        req_c6,
        calculate_action(req_c6.model_copy(update={"action": cast_normal_attack()})),
    )
    assert req_c6.character_states[CHARACTER_ID].star_jades == 7

    res_ca_c6 = calculate_action(req_c6.model_copy(update={"action": cast_charged_attack()}))
    assert len(res_ca_c6.damages) == 8  # 1 主宝石 + 7 星璇


def test_action_param_validation():
    ning = PartyMember(character=load_character("ningguang", level=90, ascension=6), constellation=0)
    with pytest.raises(ValueError, match="noscreen"):
        calculate_action(ActionRequest(party=[ning], caster_index=0, active_index=0, action=cast_skill(noscreen=2)))
    with pytest.raises(ValueError, match="jade"):
        calculate_action(ActionRequest(party=[ning], caster_index=0, active_index=0, action=cast_burst(jade=7)))
    with pytest.raises(ValueError, match="screen"):
        calculate_action(ActionRequest(party=[ning], caster_index=0, active_index=0, action=cast_burst(screen=7)))


def test_battle_screen_burst_snapshot_c2_a4_and_switch_reset():
    ning = PartyMember(
        character=load_character("ningguang", level=90, ascension=6),
        constellation=2,
        weapon=load_weapon("kagurasverity", level=90, ascension=6, refinement=1),
    )
    zhongli = PartyMember(
        character=load_character("zhongli", level=90, ascension=6),
        constellation=0,
        weapon=load_weapon("favoniuslance", level=90, ascension=6, refinement=1),
    )

    # 1. 战技展开璇玑屏 -> 冲刺触发突破四(+12% 岩伤) -> 爆发消耗璇玑屏(12枚宝石)并触发C2重置战技冷却 -> 立刻再放战技
    result = simulate_battle(
        BattleRequest(
            party=[ning, zhongli],
            damage_mode="expected",
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="ningguang", action="skill"),
                        ActionCommand(actor="ningguang", action="dash"),
                        ActionCommand(actor="ningguang", action="burst"),
                        ActionCommand(actor="ningguang", action="skill"),
                        Wait(frames=180),
                    ]
                )
            ],
        )
    )
    assert result.error is None
    dmg_logs = [log for log in result.logs if log.kind == "damage"]
    burst_hits = [log for log in dmg_logs if log.details.get("action") in ("burst", "screen_gem")]
    skill_hits = [log for log in dmg_logs if log.details.get("action") == "skill"]
    assert len(burst_hits) == 12
    assert len(skill_hits) == 2

    # 确认突破四 12% 岩伤增益落在了爆发命中上
    first_burst_buffs = [b["name"] for b in burst_hits[0].details["buff_usages"]]
    assert "储之千日，用之一刻" in first_burst_buffs

    # 2. 普攻攒 2 枚星璇后切人，退场清空星璇；回来直接重击只发射 1 枚主宝石
    swap_res = simulate_battle(
        BattleRequest(
            party=[ning, zhongli],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="ningguang", action="normal"),
                        ActionCommand(actor="ningguang", action="normal"),
                        Swap(actor="zhongli"),
                        Wait(frames=60),
                        Swap(actor="ningguang"),
                        ActionCommand(actor="ningguang", action="charged_attack"),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    assert swap_res.error is None
    ca_hits = [log for log in swap_res.logs if log.kind == "damage" and log.details.get("action") == "charged_attack"]
    assert len(ca_hits) == 1

    # 3. 战技第 17 帧锁面板 + 爆发消耗屏风沿用战技第 17 帧快照（不吃第 20 帧才上的宗室/班尼特增益，而爆发自身第 0 帧吃）
    # 这里用外部 Buff 测试：在战技之后、爆发之前，给凝光挂攻击力 Buff，验证 burst 本身吃到了，screen_gem 仍用战技第 17 帧快照（未吃到）
    snap_res = simulate_battle(
        BattleRequest(
            party=[ning, zhongli],
            damage_mode="expected",
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor="ningguang", action="skill"),
                        ActionCommand(actor="ningguang", action="dash"),
                        ActionCommand(actor="ningguang", action="burst"),
                        Wait(frames=180),
                    ]
                )
            ],
        )
    )
    # 战技在先，dash 触发突破四 12% 岩伤在后，故 screen_gem（沿用战技第 17 帧快照）不应有突破四增益，而 burst（第 0 帧快照）应有！
    assert snap_res.error is None
    snap_dmgs = [log for log in snap_res.logs if log.kind == "damage"]
    q_gems = [log for log in snap_dmgs if log.details.get("action") == "burst"]
    s_gems = [log for log in snap_dmgs if log.details.get("action") == "screen_gem"]
    assert len(q_gems) == 6
    assert len(s_gems) == 6
    assert "储之千日，用之一刻" in [b["name"] for b in q_gems[0].details["buff_usages"]]
    assert "储之千日，用之一刻" not in [b["name"] for b in s_gems[0].details["buff_usages"]]
    assert q_gems[0].details["amount"] > s_gems[0].details["amount"]


def test_battle_variants_follow_seed_and_animation_state():
    ning = PartyMember(
        character=load_character("ningguang", level=90, ascension=6),
        constellation=0,
        weapon=load_weapon("kagurasverity", level=90, ascension=6, refinement=1),
    )

    def run(steps, seed=0):
        result = simulate_battle(BattleRequest(party=[ning], seed=seed, rotations=[Rotation(steps=steps)]))
        assert result.error is None
        return result

    def starts(result, action):
        return [log.frame for log in result.logs if log.kind == "action_start" and log.details.get("action") == action]

    # 普攻变体按战斗随机源抽取：不同种子得到不同的普攻节奏（gcsim 同样每次迭代随机）。
    normals = [ActionCommand(actor="ningguang", action="normal") for _ in range(6)] + [Wait(frames=60)]
    rhythms = {tuple(starts(run(normals, seed), "normal_attack_1")) for seed in range(8)}
    assert len(rhythms) > 1

    # 冲刺后普攻固定为左手（29 帧出手 + 10 帧飞行）。紧接重击省 15 帧前摇（左手重击 35 帧）；
    # 待机超过普攻动画（61 帧）后回到 Idle，重击不省前摇，变体也重新随机。
    def charge_hit(steps):
        result = run(steps)
        start = starts(result, "charged_attack")[0]
        hit = next(log.frame for log in result.logs if log.kind == "damage" and log.details.get("action") == "charged_attack")
        return hit - start

    dash_normal = [ActionCommand(actor="ningguang", action="dash"), ActionCommand(actor="ningguang", action="normal")]
    assert charge_hit(dash_normal + [ActionCommand(actor="ningguang", action="charged_attack"), Wait(frames=90)]) == 35 - 15 + 10
    idle = charge_hit(dash_normal + [Wait(frames=120), ActionCommand(actor="ningguang", action="charged_attack"), Wait(frames=120)])
    assert idle in (58 + 10, 66 + 10)  # 左手之后只会抽到右手或旋身，且不省前摇

    # 同一种子重复运行结果一致（星璇赋予不受旧施放对象 id 复用影响）。
    long = normals[:-1] + [ActionCommand(actor="ningguang", action="charged_attack")] * 1 + normals
    totals = {run(long, 3).total_damage for _ in range(5)}
    assert len(totals) == 1
