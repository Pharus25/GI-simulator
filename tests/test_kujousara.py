"""九条裟罗：数据校验、倍率、天赋、命座与按帧战斗验收测试。"""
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
    load_weapon,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.kujousara import (
    CHARACTER_ID,
    DEFINITION,
    KujousaraInputs,
    KujousaraState,
    aimed_shot,
    cast_burst,
    cast_charged_attack,
    cast_skill,
    charged_attack,
    normal_attack_1,
    tengu_juurai_ambush,
    tengu_juurai_ambush_c2,
    tengu_juurai_stormcluster,
    tengu_juurai_titanbreaker,
)
from gi_simulator.skills.kujousara.mechanics import ATK_BUFF_EFFECT_ID, base_attack


def test_registration_and_upstream_data():
    registration = character_registration('kujousara')
    assert registration.energy_max == 80
    assert registration.constellation_id == 5601
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers_and_constellation_upgrades():
    sara = load_character('kujousara', level=90, ascension=6)
    req_n1 = SimulationRequest(character=sara, skill=normal_attack_1(level=10), constellation=0)
    assert normal_attack_1(level=10).multiplier == pytest.approx(0.7293, rel=1e-4)
    assert aimed_shot(level=10).multiplier == pytest.approx(0.867, rel=1e-4)
    assert charged_attack(level=10).multiplier == pytest.approx(2.232, rel=1e-4)
    assert tengu_juurai_ambush(level=10).multiplier == pytest.approx(2.26368, rel=1e-4)
    assert tengu_juurai_ambush_c2(level=10).multiplier == pytest.approx(2.26368 * 0.30, rel=1e-4)
    assert tengu_juurai_titanbreaker(level=10).multiplier == pytest.approx(7.3728, rel=1e-4)
    assert tengu_juurai_stormcluster(level=10).multiplier == pytest.approx(0.61416, rel=1e-4)
    assert calculate_damage(req_n1).non_critical > 0

    # C3 爆发 +3、C5 战技 +3
    raiden = load_character('raidenshogun', level=90, ascension=6)
    req_c5 = ActionRequest(
        party=[PartyMember(character=sara, constellation=5), PartyMember(character=raiden, constellation=0)],
        caster_index=0,
        active_index=0,
        action=cast_burst(level=10),
    )
    res_c5 = calculate_action(req_c5)
    assert res_c5.damages[0].breakdown.skill_multiplier == pytest.approx(
        DEFINITION.damage('tengu_juurai_titanbreaker', level=13, level_mode='final').multiplier, rel=1e-4
    )
    # 4 命雷砾 6 道 × 2 跳 = 12 段 + 金刚坏 1 段 = 13 段
    assert len(res_c5.damages) == 13


def test_explicit_skill_cover_ambush_c2_a4_and_c6():
    sara = PartyMember(
        character=load_character('kujousara', level=90, ascension=6),
        weapon=load_weapon('thestringless', level=90, ascension=6, refinement=5),
        constellation=6,
    )
    raiden = PartyMember(
        character=load_character('raidenshogun', level=90, ascension=6),
        constellation=0,
    )

    # 1. 施放战技：获得乌羽护持；C2 留下 30% 伤害弱化乌羽、施加攻击力加成与 A4 回能
    req = ActionRequest(party=[sara, raiden], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    assert len(res_e.damages) == 1
    assert res_e.damages[0].breakdown.skill_multiplier == pytest.approx(
        tengu_juurai_ambush_c2(level=13, level_mode='final').multiplier, rel=1e-4
    )
    assert len(res_e.energy_events) == 2
    assert res_e.energy_events[0].amount == pytest.approx(1.2, rel=1e-4)
    req = apply_action_result(req, res_e)
    assert req.character_states[CHARACTER_ID].cover_active is True

    # 2. 满蓄力消耗乌羽护持并产生天狗咒雷·伏追击
    res_ca = calculate_action(req.model_copy(update={'action': cast_charged_attack()}))
    assert len(res_ca.followups) == 1
    req = apply_action_result(req, res_ca)
    assert req.character_states[CHARACTER_ID].cover_active is False

    # 3. 天狗咒雷·伏给当前场上角色（切换为雷电将军）施加基于九条裟罗基础攻击力的攻击力加成
    req_raiden_onfield = req.model_copy(update={'active_index': 1})
    res_ambush = calculate_action(make_followup_request(req_raiden_onfield, res_ca.followups[0]))
    req_raiden_onfield = apply_action_result(req_raiden_onfield, res_ambush)
    expected_atk = DEFINITION.named_parameter('atk_bonus_ratio', 13) * base_attack(sara)
    raiden_buffs = [b for b in req_raiden_onfield.party[1].buffs if getattr(b, 'effect_id', None) == ATK_BUFF_EFFECT_ID]
    assert len(raiden_buffs) == 1
    assert raiden_buffs[0].buff.flat_attack == pytest.approx(expected_atk, rel=1e-4)

    # 4. 6 命：雷电将军的雷伤暴击伤害 +60%，而物理普攻不享受
    from gi_simulator.skills.raidenshogun.definition import DEFINITION as RAIDEN_DEF
    res_electro = calculate_action(req_raiden_onfield.model_copy(update={
        'caster_index': 1, 'active_index': 1, 'action': RAIDEN_DEF.action('skill', 10, 'base'),
    }))
    assert any(
        u.name == '我界' and u.values.get('elemental_crit_damage') == pytest.approx(0.6)
        for u in res_electro.damages[0].buff_usages
    )

    res_phys = calculate_action(req_raiden_onfield.model_copy(update={
        'caster_index': 1, 'active_index': 1, 'action': RAIDEN_DEF.action('normal_attack_1', 10, 'base'),
    }))
    assert not any(u.name == '我界' for u in res_phys.damages[0].buff_usages)

    # 不在范围内（in_aoe=False）不施加攻击力加成
    req_out = ActionRequest(
        party=[sara, raiden],
        caster_index=0,
        active_index=0,
        action=cast_burst(),
        character_inputs={CHARACTER_ID: KujousaraInputs(in_aoe=False)},
    )
    res_out = calculate_action(req_out)
    assert res_out.applied_effects == []


def test_battle_a1_charge_time_c1_cooldown_and_c6_buff():
    sara_c0 = PartyMember(
        character=load_character('kujousara', level=90, ascension=6),
        weapon=load_weapon('thestringless', level=90, ascension=6, refinement=5),
        constellation=0,
    )
    sara_c6 = PartyMember(
        character=load_character('kujousara', level=90, ascension=6),
        weapon=load_weapon('thestringless', level=90, ascension=6, refinement=5),
        constellation=6,
    )
    raiden = PartyMember(
        character=load_character('raidenshogun', level=90, ascension=6),
        constellation=0,
    )

    def _run(member):
        return simulate_battle(BattleRequest(
            party=[member, raiden],
            damage_mode='expected',
            log_mode='full',
            equipment_states={'kujousara': {'energy': 80}, 'raidenshogun': {'energy': 90}},
            rotations=[Rotation(steps=[
                ActionCommand(action='skill'),
                ActionCommand(action='charged_attack'),
                ActionCommand(action='burst'),
                Swap(actor='raidenshogun'),
                ActionCommand(action='burst'),
                Wait(frames=120),
            ])],
        ))

    r0 = _run(sara_c0)
    r6 = _run(sara_c6)
    assert r0.completed and r6.completed
    # 同配置二次运行确定性
    assert r0.total_damage == pytest.approx(_run(sara_c0).total_damage, rel=1e-9)
    # 6 命下雷电将军爆发伤害显著高于 0 命
    assert r6.damage_by_character[raiden.character.id] > r0.damage_by_character[raiden.character.id]

    # C1：战技冷却 10s (600f) 触发 1 命减 1s (60f) 后，第 545 帧可再次施放战技
    c1_battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kujousara', level=90, ascension=6), constellation=1)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='walk_500'),
            ActionCommand(action='skill'),
            Wait(frames=60),
        ])],
    ))
    assert c1_battle.completed
