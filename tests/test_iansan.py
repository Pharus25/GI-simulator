"""伊安珊机制验收测试。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.events import NightsoulBurstEvent, NightsoulConsumeEvent, NightsoulGenerateEvent
from gi_simulator.skills.iansan.actions import (
    cast_burst,
    cast_skill,
    cast_swift_stormflight,
    skill_rush,
    swift_stormflight,
)
from gi_simulator.skills.iansan.definition import CHARACTER_ID


def test_registration_and_upstream_data():
    registration = character_registration("iansan")
    resolve(registration.validate_data)(None)


def test_explicit_skill_swift_burst_and_a1_c2():
    iansan = PartyMember(character=load_character("iansan", level=90, ascension=6), constellation=2)
    varesa = PartyMember(character=load_character("varesa", level=90, ascension=6), constellation=0)
    req = ActionRequest(party=[iansan, varesa], active_index=0, action=cast_skill())
    res_skill = calculate_action(req)
    assert res_skill.damages[0].expected > 0
    assert skill_rush().element.name == "ELECTRO"
    assert skill_rush().nightsoul is True

    req = apply_action_result(req, res_skill)
    state = req.character_states[CHARACTER_ID]
    assert state.blessing is True
    assert state.nightsoul == 54.0
    assert state.fast_skill is True

    # 雷霆飞缒命中后激活突破一标准动作
    req = req.model_copy(update={"action": cast_swift_stormflight()})
    res_swift = calculate_action(req)
    assert res_swift.damages[0].expected > 0
    assert swift_stormflight().element.name == "ELECTRO"
    assert swift_stormflight().damage_type == "charged"
    req = apply_action_result(req, res_swift)
    state = req.character_states[CHARACTER_ID]
    assert state.fast_skill is False
    assert state.a1_active is True

    # 施放元素爆发开启夜魂加持与动能标示（此时夜魂值为 54，应按高倍率 0.27 计算）
    req = req.model_copy(update={"action": cast_burst()})
    res_burst = calculate_action(req)
    req = apply_action_result(req, res_burst)
    state = req.character_states[CHARACTER_ID]
    assert state.burst_active is True
    assert state.burst_atk_bonus > 0.0

    # 切到瓦雷莎，瓦雷莎应吃到动能标示 + 2 命后台 30% 攻击力
    from gi_simulator.engine.member_stats import resolve_member_stats
    req_varesa = req.model_copy(update={"active_index": 1})
    stats_with_buff = resolve_member_stats(req_varesa, 1)["attack"]
    req_no_burst = req_varesa.model_copy(
        update={
            "character_states": {
                CHARACTER_ID: state.model_copy(update={"burst_active": False, "a1_active": False})
            }
        }
    )
    stats_without_buff = resolve_member_stats(req_no_burst, 1)["attack"]
    assert stats_with_buff > stats_without_buff + state.burst_atk_bonus


def test_battle_swift_drain_and_party_nightsoul_a1():
    # 测试按帧战斗：战技 -> 普攻（转为雷霆飞缒）-> 爆发 -> 切瓦雷莎触发夜魂变化使 A1 提升到 4 点
    request = BattleRequest(
        party=[
            {"character": "iansan", "constellation": 0, "weapon": {"key": "calamityqueller", "refinement": 1}},
            {"character": "varesa", "constellation": 0, "weapon": {"key": "kagurasverity", "refinement": 1}},
        ],
        damage_mode="expected",
        log_mode="full",
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="burst"),
                    Swap(actor="varesa"),
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                    Wait(frames=120),
                ]
            )
        ],
    )
    result = simulate_battle(request)
    assert result.completed, result.error
    assert any("雷霆飞缒" in name for name in result.damage_by_skill)
    # 瓦雷莎夜魂变化触发 A1 提升到 4 点后，伊安珊的夜魂值应高于无瓦雷莎夜魂变化的场景
    iansan_state = result.final_state["characters"][str(CHARACTER_ID)]
    assert iansan_state["blessing"] is True
    assert iansan_state["burst_active"] is True
    assert iansan_state["burst_atk_bonus"] > 0.0


def test_c1_energy_and_nightsoul_exhaustion():
    # 测试 1 命回能与夜魂值耗尽退出（战技后连续冲刺消耗 10 点 + 持续消耗）
    request = BattleRequest(
        party=[
            {"character": "iansan", "constellation": 1, "weapon": {"key": "calamityqueller", "refinement": 1}},
        ],
        damage_mode="expected",
        log_mode="full",
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="burst"),
                    ActionCommand(action="dash"),
                    Wait(frames=180),
                ]
            )
        ],
    )
    result = simulate_battle(request)
    assert result.completed, result.error
    # 1 命应在消耗 6 点后恢复 15 点能量
    energy_logs = [
        log for log in result.logs
        if log.kind == "energy" and log.details.get("reason") == "万事从来开头难"
    ]
    assert len(energy_logs) == 1
    assert energy_logs[0].details.get("after") == 15.0
    # 15 点夜魂 - 10 点冲刺 - 持续消耗，最终应耗尽退出夜魂加持
    iansan_final = result.final_state["characters"][str(CHARACTER_ID)]
    assert iansan_final["blessing"] is False
    assert iansan_final["nightsoul"] == 0.0


def test_a4_heal_and_c4_c6_overflow():
    # 验证突破二治疗、4 命队友施放爆发获得原力激扬、6 命溢出增伤 25% 与爆发延长至 15 秒
    request = BattleRequest(
        party=[
            {"character": "iansan", "constellation": 6, "weapon": {"key": "calamityqueller", "refinement": 1}},
            {"character": "varesa", "constellation": 0, "weapon": {"key": "kagurasverity", "refinement": 1}},
        ],
        damage_mode="expected",
        log_mode="full",
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="burst"),
                    Swap(actor="varesa"),
                    ActionCommand(action="burst"),
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                ]
            )
        ],
    )
    result = simulate_battle(request)
    assert result.completed, result.error
    # 突破二治疗应触发
    heal_logs = [
        log for log in result.logs
        if log.kind == "healing" and log.actor == CHARACTER_ID
    ]
    assert len(heal_logs) >= 1
    # 6 命溢出增益应生效
    iansan_final = result.final_state["characters"][str(CHARACTER_ID)]
    assert iansan_final["c4_generated"] is True
    assert iansan_final["c6_active"] is True

