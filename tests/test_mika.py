"""米卡：数据校验、倍率、命座、天赋与按帧战斗验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.mika import (
    CHARACTER_ID,
    MikaInputs,
    MikaState,
    cast_burst,
    cast_skill,
    cast_skill_hold,
    normal_attack_1,
    skill_flowfrost_arrow,
    skill_rimestar_flare,
    skill_rimestar_shard,
)
from gi_simulator.skills.mika.actions import normal_attack_4_hit_1, normal_attack_4_hit_2
from gi_simulator.skills.mika.mechanics import eagleplume_heal_icd_frames


def test_registration_and_upstream_data():
    registration = character_registration('mika')
    assert registration.energy_max == 70
    assert registration.constellation_id == 8001
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers_and_constellation_upgrades():
    mika_c0 = load_character('mika', level=90, ascension=6)
    req_n1 = SimulationRequest(character=mika_c0, skill=normal_attack_1(level=10), constellation=0)
    res_n1 = calculate_damage(req_n1)
    assert normal_attack_1(level=10).multiplier == pytest.approx(0.855202, rel=1e-4)
    assert res_n1.non_critical > 0

    # 普攻第四段为两击
    assert normal_attack_4_hit_1(level=10).multiplier == pytest.approx(0.54587, rel=1e-4)
    assert normal_attack_4_hit_2(level=10).multiplier == pytest.approx(0.54587, rel=1e-4)

    # 战技点按/长按/破片 10 级倍率
    assert skill_flowfrost_arrow(level=10).multiplier == pytest.approx(1.2096, rel=1e-4)
    assert skill_rimestar_flare(level=10).multiplier == pytest.approx(1.5120, rel=1e-4)
    assert skill_rimestar_shard(level=10).multiplier == pytest.approx(0.4536, rel=1e-4)

    # 三命爆发 +3、五命战技 +3
    eula = load_character('eula', level=90, ascension=6)
    req_c5 = ActionRequest(
        party=[PartyMember(character=mika_c0, constellation=5), PartyMember(character=eula, constellation=0)],
        caster_index=0,
        active_index=0,
        action=cast_skill(level=10),
    )
    res_c5 = calculate_action(req_c5)
    assert res_c5.damages[0].breakdown.skill_multiplier == pytest.approx(1.4280, rel=1e-4)


def test_detector_stacks_a1_a4_c2_c6_and_recast_clear():
    mika = PartyMember(character=load_character('mika', level=90, ascension=6), constellation=6)
    eula = PartyMember(character=load_character('eula', level=90, ascension=6), constellation=0)

    # 1. 长按战技 + 3 枚破片 + C2（信标 1 层 + 破片 3 层 = 4 层）
    req = ActionRequest(
        party=[mika, eula],
        caster_index=0,
        active_index=0,
        action=cast_skill_hold(),
        character_inputs={CHARACTER_ID: MikaInputs(rimestar_shard_count=3)},
    )
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill)
    state = req.character_states[CHARACTER_ID]
    assert len(res_skill.damages) == 4
    assert state.soulwind_active is True
    assert state.detector_stacks == 4

    # 2. 施放爆发开启鹰翎，切优菈暴击触发 A4 再叠 1 层至 5 层上限（C6）
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_burst)
    assert req.character_states[CHARACTER_ID].eagleplume_active is True
    assert len(res_burst.healings) == 2

    from gi_simulator.skills.eula import normal_attack_1 as eula_n1
    from gi_simulator.models.actions import HitContext
    req_eula = req.model_copy(update={
        'caster_index': 1,
        'active_index': 1,
        'action': eula_n1(),
        'hit_contexts': [HitContext(hit=True, critical=True)],
    })
    res_eula = calculate_action(req_eula)
    req = apply_action_result(req, res_eula)
    state = req.character_states[CHARACTER_ID]
    assert state.detector_stacks == 5
    assert state.a4_triggered is True
    assert len(res_eula.followups) == 1  # 显式模式下触发鹰翎治疗追击

    # 独立算式验证：本击吃 4 层侦明 (+40%) + C6 (+60% 物理暴伤)；触发 A4 后下一击吃满 5 层 (+50%)
    eula_plain = calculate_damage(SimulationRequest(character=eula.character, skill=eula_n1()))
    eula_buffed = res_eula.damages[0]
    expected_crit_4 = (
        eula_plain.non_critical
        * ((eula_plain.breakdown.damage_bonus_multiplier + 0.40) / eula_plain.breakdown.damage_bonus_multiplier)
        * (eula_plain.critical / eula_plain.non_critical + 0.60)
    )
    assert eula_buffed.critical == pytest.approx(expected_crit_4, rel=1e-6)

    res_eula_2 = calculate_action(req.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': eula_n1()}))
    expected_crit_5 = (
        eula_plain.non_critical
        * ((eula_plain.breakdown.damage_bonus_multiplier + 0.50) / eula_plain.breakdown.damage_bonus_multiplier)
        * (eula_plain.critical / eula_plain.non_critical + 0.60)
    )
    assert res_eula_2.damages[0].critical == pytest.approx(expected_crit_5, rel=1e-6)

    # 再次施放点按战技：清除原有灵风与侦明层数，按新命中（C2 + 额外命中 1 名敌人 = 2 层）重新计数
    req_recast = req.model_copy(update={
        'caster_index': 0,
        'active_index': 0,
        'action': cast_skill(),
        'character_inputs': {CHARACTER_ID: MikaInputs(extra_enemies_hit=1)},
    })
    res_recast = calculate_action(req_recast)
    req = apply_action_result(req, res_recast)
    state = req.character_states[CHARACTER_ID]
    assert state.detector_stacks == 2
    assert state.a4_triggered is False


def test_c1_eagleplume_heal_icd_and_c4_energy_and_battle_timings():
    mika_c0 = PartyMember(character=load_character('mika', level=90, ascension=6), constellation=0)
    mika_c1 = PartyMember(character=load_character('mika', level=90, ascension=6), constellation=1)
    state = MikaState(soulwind_active=True, skill_level=10, eagleplume_level=10)
    assert eagleplume_heal_icd_frames(state, mika_c0) == 150
    # C1 降低 22%（10级战技攻速）：int(150 * 0.78) = 117 帧
    assert eagleplume_heal_icd_frames(state, mika_c1) == 117

    # 按帧战斗：C4 鹰翎治疗回能、灵风提升优菈普攻攻速、状态到期清除
    eula = PartyMember(character=load_character('eula', level=90, ascension=6), constellation=0)
    mika_c4 = PartyMember(character=load_character('mika', level=90, ascension=6), constellation=4)
    battle = simulate_battle(
        BattleRequest(
            party=[mika_c4, eula],
            equipment_states={'mika': {'energy': 70}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='mika', action=cast_skill()),
                        ActionCommand(actor='mika', action=cast_burst()),
                        Swap(actor='eula'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        Wait(frames=960),
                    ]
                )
            ],
        )
    )
    assert battle.error is None
    # 爆发消耗 70 能量，C4 至少恢复 1 次（3 点）能量，且战技产 4 球
    assert battle.final_state['equipment'][str(CHARACTER_ID)]['energy'] > 3.0
    final_state = battle.final_state['characters'][str(CHARACTER_ID)]
    assert final_state['soulwind_active'] is False
    assert final_state['eagleplume_active'] is False
    assert final_state['detector_stacks'] == 0
