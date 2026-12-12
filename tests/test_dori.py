"""多莉：注册校验、显式动作规则与按帧战斗验收测试。"""
import pytest
from enka.enums.gi import Element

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
from gi_simulator.models.buffs import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.health import HealthState
from gi_simulator.skills.dori import (
    CHARACTER_ID,
    DEFINITION,
    DoriInputs,
    DoriState,
    cast_burst,
    cast_skill,
)


def test_registration_and_upstream_data():
    registration = character_registration("dori")
    assert registration.energy_max == 80
    resolve(registration.validate_data)(None)


def test_explicit_skill_c1_a4_and_state_roundtrip():
    dori_c0 = PartyMember(
        character=load_character("dori", level=90, ascension=6),
        constellation=0,
        buffs=[Buff(name="测试充能", energy_recharge=250)],  # 总充能 350% -> 17.5 -> 封顶 15
    )
    req_c0 = ActionRequest(
        party=[dori_c0],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        character_inputs={CHARACTER_ID: DoriInputs(after_sales_hits=3, trigger_a4=True)},
    )
    res_c0 = calculate_action(req_c0)
    assert len(res_c0.damages) == 3  # 1 炮 + 2 售后弹（C0 上限）
    assert len(res_c0.energy_events) == 1
    assert res_c0.energy_events[0].amount == pytest.approx(15.0)

    dori_c1 = PartyMember(character=load_character("dori", level=90, ascension=6), constellation=1)
    req_c1 = req_c0.model_copy(update={"party": [dori_c1]})
    res_c1 = calculate_action(req_c1)
    assert len(res_c1.damages) == 4  # C1: 1 炮 + 3 售后弹

    # 状态 JSON 往返
    state = DoriState(jinni_active=True, c6_infusion=True, burst_snap_heal_bonus=0.25)
    assert DoriState.model_validate_json(state.model_dump_json()) == state


def test_explicit_c6_infusion_and_talent_upgrades():
    dori_c6 = PartyMember(
        character=load_character("dori", level=90, ascension=6),
        constellation=6,
        buffs=[Buff(name="测试雷伤", elemental_damage_bonus={Element.ELECTRO: 100})],
    )
    assert DEFINITION.talent_level("combat3", 10, 6, "base") == 13
    assert DEFINITION.talent_level("combat2", 10, 6, "base") == 13

    req_e = ActionRequest(party=[dori_c6], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req_e)
    req_n1 = apply_action_result(req_e, res_e).model_copy(
        update={"action": SkillAction(character_key="dori", character_id=CHARACTER_ID, key="normal_attack_1")}
    )
    res_n1 = calculate_action(req_n1)
    assert any(u.name == "测试雷伤" for u in res_n1.damages[0].buff_usages)


def test_battle_burst_ticks_healing_energy_c2_c4_and_a1():
    dori = PartyMember(character=load_character("dori", level=90, ascension=6), constellation=6)
    fischl = PartyMember(character=load_character("fischl", level=90, ascension=6), constellation=0)
    nahida = PartyMember(character=load_character("nahida", level=90, ascension=6), constellation=0)

    result = simulate_battle(
        BattleRequest(
            party=[dori, fischl, nahida],
            health_states={
                "dori": HealthState(current=5000, maximum=20000),
                "fischl": HealthState(current=4000, maximum=15000),
                "nahida": HealthState(current=12000, maximum=12000),
            },
            equipment_states={"dori": {"energy": 80}, "fischl": {"energy": 10}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action="burst"),
                        ActionCommand(action="skill"),
                        ActionCommand(action="normal"),
                        ActionCommand(action="normal"),
                        Swap(actor="fischl"),
                        ActionCommand(action="skill"),
                        Swap(actor="nahida"),
                        ActionCommand(action="skill"),
                        Wait(frames=800),
                    ]
                )
            ],
            damage_mode="expected",
            log_mode="full",
            seed=1,
        )
    )
    assert result.completed

    connector_hits = [log for log in result.logs if log.kind == "damage" and log.details.get("skill") == "卡萨扎莱宫的无微不至 · 连接伤害"]
    c2_hits = [log for log in result.logs if log.kind == "damage" and log.details.get("skill") == "特许经营 · 镇灵炮"]
    after_sales = [log for log in result.logs if log.kind == "damage" and log.details.get("skill") == "镇灵之灯·烦恼解决炮 · 售后服务弹伤害"]
    assert len(connector_hits) == 32
    assert len(c2_hits) == 6
    assert len(after_sales) == 3  # C1+

    # 施放瞬间不治疗：第 11 帧起每 120 帧共 6 次治疗与回能
    cast = next(log.frame for log in result.logs if log.kind == "action_start" and log.details["action"] == "burst")
    expected = [cast + 11 + 120 * i for i in range(6)]
    burst_names = ("action_resolved", "dori.burst_heal")
    assert [log.frame for log in result.logs if (log.kind, log.details.get("action")) == burst_names] == expected
    regen = [log.frame for log in result.logs if log.kind == "energy" and "卡萨扎莱宫" in str(log.details.get("reason"))]
    assert regen == expected
    heal_frames = [log.frame for log in result.logs if log.kind == "healing" and log.actor == CHARACTER_ID]
    assert cast not in heal_frames and set(expected) <= set(heal_frames)


def test_battle_a1_requires_jinni_active():
    dori = PartyMember(character=load_character("dori", level=90, ascension=6), constellation=0)
    nahida = PartyMember(character=load_character("nahida", level=90, ascension=6), constellation=0)

    # 未开爆发：触发超激化不应缩短战技冷却
    res_no_burst = simulate_battle(
        BattleRequest(
            party=[nahida, dori],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action="skill"),
                        Swap(actor="dori"),
                        ActionCommand(action="skill"),
                        Wait(frames=120),
                    ]
                )
            ],
            log_mode="full",
            seed=1,
        )
    )
    assert res_no_burst.completed
    a1_logs = [log for log in res_no_burst.logs if log.kind == "cooldown" and "reduced" in log.details]
    assert len(a1_logs) == 0

    # 开爆发后：灯中幽精存在期间触发超激化缩短战技冷却 60 帧
    res_with_burst = simulate_battle(
        BattleRequest(
            party=[nahida, dori],
            equipment_states={"dori": {"energy": 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action="skill"),
                        Swap(actor="dori"),
                        ActionCommand(action="burst"),
                        ActionCommand(action="skill"),
                        Wait(frames=120),
                    ]
                )
            ],
            log_mode="full",
            seed=1,
        )
    )
    assert res_with_burst.completed
    a1_logs_with_burst = [log for log in res_with_burst.logs if log.kind == "cooldown" and log.details.get("reduced") == 60]
    assert len(a1_logs_with_burst) >= 1


def test_battle_normal_chain_c6_heal_and_skill_travel():
    """普攻接普攻走完整段动画（44 / 46 帧）；六命附魔 3 秒内的普攻命中治疗；travel 推迟炮弹命中。"""
    dori = PartyMember(character=load_character("dori", level=90, ascension=6), constellation=6)
    steps = [ActionCommand(action=SkillAction(character_key="dori", character_id=CHARACTER_ID, key="skill", params={"travel": 20}))] + [ActionCommand(action="normal")] * 3
    result = simulate_battle(BattleRequest(party=[dori], rotations=[Rotation(steps=steps + [Wait(frames=60)])], log_mode="full"))
    starts = [log.frame for log in result.logs if log.kind == "action_start" and log.details["action"].startswith("normal_attack")]
    assert [b - a for a, b in zip(starts, starts[1:])] == [44, 46]
    damage = [(log.frame, log.details["skill"]) for log in result.logs if log.kind == "damage"]
    assert damage[0][0] == 16 + 20
    # 三段普攻命中第 44+27、88+19、88+33、134+60 帧；第 194 帧附魔已结束，不再治疗
    heals = [log.frame for log in result.logs if log.kind == "healing"]
    assert heals == [71, 107, 121]


def test_battle_skill_respects_custom_hit_frames():
    dori = PartyMember(character=load_character("dori", level=90, ascension=6), constellation=0)
    result = simulate_battle(
        BattleRequest(
            party=[dori],
            rotations=[Rotation(steps=[ActionCommand(action="skill"), Wait(frames=60)])],
            timing_profile={"dori.skill": {"hit_frames": [40.0]}},
            log_mode="full",
        )
    )
    first = next(log.frame for log in result.logs if log.kind == "damage")
    assert first == 40
