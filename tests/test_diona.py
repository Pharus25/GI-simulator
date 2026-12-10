"""character diona: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.events import ShieldEvent
from gi_simulator.models.health import HealthState
from gi_simulator.skills.diona import (
    CHARACTER_ID,
    DionaInputs,
    DionaState,
    cast_burst,
    cast_charged_attack,
    cast_skill,
)
from gi_simulator.skills.diona.definition import DEFINITION


def test_registration_and_upstream_data():
    registration = character_registration('diona')
    resolve(registration.validate_data)(None)


def test_single_hits_and_constellation_level_upgrades():
    diona_c0 = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=0)
    diona_c3 = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=3)
    diona_c5 = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=5)

    n1 = calculate_action(
        ActionRequest(
            party=[diona_c0],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='diona', character_id=CHARACTER_ID, key='normal_attack_1'),
        )
    ).damages[0]
    aim_phys = calculate_action(
        ActionRequest(party=[diona_c0], caster_index=0, active_index=0, action=cast_charged_attack(hold=0))
    ).damages[0]
    aim_cryo = calculate_action(
        ActionRequest(party=[diona_c0], caster_index=0, active_index=0, action=cast_charged_attack(hold=1))
    ).damages[0]

    assert n1.expected > 0
    assert aim_phys.expected > n1.expected
    assert aim_cryo.expected > aim_phys.expected

    # 独立算式：C5 战技 Lv13 vs C0 Lv10 倍率比，再乘 C2 的 +15% 增伤（迪奥娜突破自带 24% 冰伤）
    paw_c0 = calculate_action(
        ActionRequest(party=[diona_c0], caster_index=0, active_index=0, action=cast_skill(level=10, hold=0))
    )
    paw_c5 = calculate_action(
        ActionRequest(party=[diona_c5], caster_index=0, active_index=0, action=cast_skill(level=10, hold=0))
    )
    assert len(paw_c0.damages) == 2
    assert len(paw_c5.damages) == 2
    ratio_skill = DEFINITION.parameter('combat2', 'param1', 13) / DEFINITION.parameter('combat2', 'param1', 10)
    assert paw_c5.damages[0].expected == pytest.approx(
        paw_c0.damages[0].expected * ratio_skill * (1.0 + 0.24 + 0.15) / (1.0 + 0.24), rel=1e-6
    )

    # C3 爆发 Lv13 vs C0 Lv10 倍率比
    burst_c0 = calculate_action(
        ActionRequest(party=[diona_c0], caster_index=0, active_index=0, action=cast_burst(level=10))
    )
    burst_c3 = calculate_action(
        ActionRequest(party=[diona_c3], caster_index=0, active_index=0, action=cast_burst(level=10))
    )
    ratio_burst = DEFINITION.parameter('combat3', 'param1', 13) / DEFINITION.parameter('combat3', 'param1', 10)
    assert burst_c3.damages[0].expected == pytest.approx(burst_c0.damages[0].expected * ratio_burst, rel=1e-6)


def test_skill_hold_and_c2_shield_absorption():
    diona_c0 = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=0)
    diona_c2 = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=2)

    res_tap = calculate_action(
        ActionRequest(party=[diona_c0], caster_index=0, active_index=0, action=cast_skill(level=10, hold=0))
    )
    res_hold = calculate_action(
        ActionRequest(party=[diona_c0], caster_index=0, active_index=0, action=cast_skill(level=10, hold=1))
    )
    res_hold_c2 = calculate_action(
        ActionRequest(party=[diona_c2], caster_index=0, active_index=0, action=cast_skill(level=10, hold=1))
    )

    assert len(res_tap.damages) == 2
    assert len(res_hold.damages) == 5

    def _shield_of(member, hold: int):
        res = simulate_battle(
            BattleRequest(
                party=[member],
                rotations=[Rotation(steps=[ActionCommand(actor='diona', action=cast_skill(hold=hold))])],
            )
        )
        assert res.error is None
        return next(e for e in res.logs if e.kind == 'shield')

    shield_tap = _shield_of(diona_c0, 0)
    shield_hold = _shield_of(diona_c0, 1)
    shield_hold_c2 = _shield_of(diona_c2, 1)

    assert shield_tap.details['element'] == 'cryo'
    assert shield_hold.details['absorption'] == pytest.approx(shield_tap.details['absorption'] * 1.75, rel=1e-6)
    assert shield_hold_c2.details['absorption'] == pytest.approx(shield_hold.details['absorption'] * 1.15, rel=1e-6)


def test_c6_hp_threshold_and_state_roundtrip():
    diona_c6 = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=6)
    diona_id = diona_c6.character.id

    # 满血 (>50%) -> 元素精通 +200
    req_high = ActionRequest(
        party=[diona_c6],
        caster_index=0,
        active_index=0,
        action=cast_burst(level=10),
        health_states={diona_id: HealthState(current=10000, maximum=10000)},
    )
    res_high = calculate_action(req_high)
    assert any(e.effect_id == 'diona.c6_em' and e.buff.elemental_mastery == 200 for e in res_high.applied_effects)

    # 低血 (<=50%) -> 受治疗加成 +30%
    req_low = ActionRequest(
        party=[diona_c6],
        caster_index=0,
        active_index=0,
        action=cast_burst(level=10),
        health_states={diona_id: HealthState(current=5000, maximum=10000)},
    )
    res_low = calculate_action(req_low)
    assert any(
        e.effect_id == 'diona.c6_heal' and e.buff.incoming_healing_bonus == pytest.approx(0.3)
        for e in res_low.applied_effects
    )

    # 状态与输入往返，且原请求不被修改
    next_req = apply_action_result(req_high, res_high)
    assert req_high.character_states == {}
    assert next_req.character_states[CHARACTER_ID].burst_field_active is True
    restored_state = DionaState.model_validate_json(next_req.character_states[CHARACTER_ID].model_dump_json())
    assert restored_state == next_req.character_states[CHARACTER_ID]
    inp = DionaInputs(hold=1, weakspot=True)
    assert DionaInputs.model_validate_json(inp.model_dump_json()) == inp


def test_battle_skill_shield_burst_ticks_c1_and_c4():
    # 长按战技：第 34..38 帧命中，护盾过期帧逐爪延长至 754；爆发第 178..778 帧共 6 跳，第 778 帧 C1 回能 15 点
    res_c1 = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('diona', level=90, ascension=6), constellation=1)],
            equipment_states={'diona': {'energy': 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='diona', action=cast_skill(hold=1)),
                        ActionCommand(actor='diona', action=cast_burst()),
                        Wait(frames=850),
                    ]
                )
            ],
        )
    )
    assert res_c1.error is None
    shield_logs = [e for e in res_c1.logs if e.kind == 'shield']
    assert len(shield_logs) == 5
    assert [e.frame for e in shield_logs] == [34, 35, 36, 37, 38]
    assert [e.details['expires'] for e in shield_logs] == [178, 322, 466, 610, 754]

    tick_logs = [e for e in res_c1.logs if e.kind == 'damage' and e.details.get('skill') == '最烈特调 · 领域持续伤害']
    assert len(tick_logs) == 6
    # skill_hold 到 burst 切换帧 37，burst 第 178..778 帧起跳 +37 = 215..815
    assert [e.frame for e in tick_logs] == [37 + 178 + 120 * i for i in range(6)]

    c1_energy = [e for e in res_c1.logs if e.kind == 'energy' and e.details.get('reason') == '特调的余韵']
    assert len(c1_energy) == 1
    assert c1_energy[0].frame == 37 + 778
    assert c1_energy[0].details['after'] - c1_energy[0].details['before'] == pytest.approx(15.0)

    # C4：领域内满蓄力瞄准射击缩短至 50 帧出手（+10 飞行 = 第 60 帧命中）
    res_c0_aim = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('diona', level=90, ascension=6), constellation=0)],
            equipment_states={'diona': {'energy': 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='diona', action=cast_burst()),
                        ActionCommand(actor='diona', action=cast_charged_attack(hold=1)),
                        Wait(frames=20),
                    ]
                )
            ],
        )
    )
    res_c4_aim = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('diona', level=90, ascension=6), constellation=4)],
            equipment_states={'diona': {'energy': 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='diona', action=cast_burst()),
                        ActionCommand(actor='diona', action=cast_charged_attack(hold=1)),
                        Wait(frames=20),
                    ]
                )
            ],
        )
    )
    aim_c0_frame = next(
        e.frame for e in res_c0_aim.logs if e.kind == 'damage' and '满蓄力瞄准射击' in e.details.get('skill', '')
    )
    aim_c4_frame = next(
        e.frame for e in res_c4_aim.logs if e.kind == 'damage' and '满蓄力瞄准射击' in e.details.get('skill', '')
    )
    assert aim_c0_frame - aim_c4_frame == 86 - 50
