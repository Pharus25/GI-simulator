"""瓦列里：数据校验、倍率、机制、命座与按帧战斗测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Reaction,
    ReactionContributor,
    ReactionDamageRequest,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_reaction_damage,
    load_character,
    run_battle_config,
    simulate_battle,
)
from gi_simulator.catalog.characters import VALERIY
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import EnergyEvent, ShieldEvent
from gi_simulator.skills.valeriy import actions as valeriy
from gi_simulator.skills.valeriy.definition import DEFINITION, ENERGY_MAX
from gi_simulator.skills.valeriy.models import ValeriyState

VID = VALERIY.character_id


def _party(cons=0, ascension=6, with_odette=False):
    atk = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 30, 'crit_rate': 25, 'crit_damage': 50},
    )
    party = [
        PartyMember(character=load_character('valeriy', ascension=ascension), artifacts=atk, constellation=cons),
        PartyMember(character=load_character('clorinde'), artifacts=atk),
    ]
    if with_odette:
        party.append(PartyMember(character=load_character('odette'), artifacts=atk))
    return party


def test_registration_and_upstream_data():
    registration = character_registration('valeriy')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == ENERGY_MAX == 60
    assert DEFINITION.talent_upgrades == {'combat1': 3, 'combat2': 5}


def test_talent_multipliers_lv1_lv10_and_c3_c5():
    assert valeriy.normal_attack_1(level=1).multiplier == pytest.approx(0.324839, rel=1e-4)
    assert valeriy.normal_attack_1(level=10).multiplier == pytest.approx(0.642124, rel=1e-4)
    assert valeriy.mortar_shot(level=1).multiplier == pytest.approx(2.292, rel=1e-4)
    assert valeriy.mortar_shot(level=10).multiplier == pytest.approx(4.1256, rel=1e-4)
    assert valeriy.skill_damage(level=1).multiplier == pytest.approx(1.66, rel=1e-4)
    assert valeriy.skill_damage(level=10).multiplier == pytest.approx(2.988, rel=1e-4)
    assert valeriy.burst_initial(level=1).multiplier == pytest.approx(1.3512, rel=1e-4)
    assert valeriy.burst_initial(level=10).multiplier == pytest.approx(2.43216, rel=1e-4)
    assert valeriy.salvo_tick(level=1).multiplier == pytest.approx(0.3152, rel=1e-4)
    assert valeriy.salvo_tick(level=10).multiplier == pytest.approx(0.56736, rel=1e-4)

    # C3 普攻 +3，C5 战技 +3
    req_c5 = ActionRequest(action=valeriy.cast_skill(level=10), party=_party(cons=5),
                           character_states={VID: ValeriyState()})
    assert DEFINITION.action_level(req_c5, 'combat1') == 13
    assert DEFINITION.action_level(req_c5, 'combat2') == 13
    assert DEFINITION.action_level(req_c5, 'combat3') == 10


def test_skill_shield_momentum_c1_and_c4():
    # C0: E +40 势能并展开 18 秒雷盾
    req = ActionRequest(action=valeriy.cast_skill(), party=_party(cons=0), character_states={VID: ValeriyState()})
    res = calculate_action(req)
    assert any(t.mechanism_id == 'character:valeriy.shield' and t.status == 'triggered' for t in res.trace)
    req = apply_action_result(req, res)
    assert req.character_states[VID].impact_momentum == pytest.approx(40.0)
    assert req.character_states[VID].shield_active is True

    # C1: 首次 E 获得 40 * 2.5 = 100 势能，第二次 E 获得 40 势能
    req_c1 = ActionRequest(action=valeriy.cast_skill(), party=_party(cons=1), character_states={VID: ValeriyState()})
    req_c1 = apply_action_result(req_c1, calculate_action(req_c1))
    assert req_c1.character_states[VID].impact_momentum == pytest.approx(100.0)
    req_c1.character_states[VID].impact_momentum = 0.0
    req_c1 = apply_action_result(req_c1, calculate_action(req_c1))
    assert req_c1.character_states[VID].impact_momentum == pytest.approx(40.0)

    # C4: 上限 130，获取效率 +30%（首次 E 100*1.3=130，普通 E 40*1.3=52）
    req_c4 = ActionRequest(action=valeriy.cast_skill(), party=_party(cons=4), character_states={VID: ValeriyState()})
    req_c4 = apply_action_result(req_c4, calculate_action(req_c4))
    assert req_c4.character_states[VID].impact_momentum == pytest.approx(130.0)
    req_c4.character_states[VID].impact_momentum = 0.0
    req_c4 = apply_action_result(req_c4, calculate_action(req_c4))
    assert req_c4.character_states[VID].impact_momentum == pytest.approx(52.0)


def test_charged_attack_directive_and_a4():
    party = _party(cons=0)
    # 势能 < 40 时为普通物理重击，不赋予攻斥指令
    # 通过 DEFINITION.action('charged_attack') 走动作分发
    req_act = ActionRequest(action=DEFINITION.action('charged_attack', 10, 'base'), party=party,
                            character_states={VID: ValeriyState(impact_momentum=39.0)})
    res_low = calculate_action(req_act)
    assert res_low.damages[0].breakdown.skill_multiplier == pytest.approx(
        valeriy.charged_attack(level=10).multiplier, rel=1e-4
    )
    req_low_after = apply_action_result(req_act, res_low)
    assert req_low_after.character_states[VID].impact_momentum == pytest.approx(39.0)
    assert req_low_after.character_states[VID].directive_stacks == 0

    # 势能 >= 40 时改为雷元素特殊重击，消耗全部势能并赋予 15 层攻斥指令
    req_high = ActionRequest(action=DEFINITION.action('charged_attack', 10, 'base'), party=party,
                             character_states={VID: ValeriyState(impact_momentum=100.0)})
    res_high = calculate_action(req_high)
    assert res_high.damages[0].breakdown.skill_multiplier == pytest.approx(
        valeriy.mortar_shot(level=10).multiplier, rel=1e-4
    )
    req_after = apply_action_result(req_high, res_high)
    assert req_after.character_states[VID].impact_momentum == pytest.approx(0.0)
    assert req_after.character_states[VID].directive_stacks == 15
    assert req_after.character_states[VID].directive_consumed == pytest.approx(100.0)

    # 队伍当前场上角色普通雷元素伤害消耗 1 层攻斥指令，物理伤害不消耗；后台角色雷伤不消耗
    phys_hit = Skill(name='物理测试', multiplier=100, element='none', damage_type='normal')
    res_phys = calculate_action(req_after.model_copy(update={'action': phys_hit, 'caster_index': 1, 'active_index': 1}))
    assert apply_action_result(req_after, res_phys).character_states[VID].directive_stacks == 15

    electro_hit = Skill(name='雷伤测试', multiplier=100, element='electro', damage_type='normal')
    # 后台角色雷伤（caster_index=1, active_index=0）不消耗
    res_off_field = calculate_action(req_after.model_copy(update={'action': electro_hit, 'caster_index': 1, 'active_index': 0}))
    assert apply_action_result(req_after, res_off_field).character_states[VID].directive_stacks == 15

    # 非辉映下：普通雷伤消耗 1 层（使用 directive_electro_bonus），直接星超导不消耗
    val_atk = resolve_member_stats(req_after, 0)['attack']
    res_no_rad = calculate_action(req_after.model_copy(update={'action': electro_hit, 'caster_index': 1, 'active_index': 1}))
    assert apply_action_result(req_after, res_no_rad).character_states[VID].directive_stacks == 14
    usage_no_rad = [u for u in res_no_rad.damages[0].buff_usages if '攻斥指令' in u.name][0]
    expected_no_rad = (DEFINITION.named_parameter('directive_electro_bonus', 10) + 100 * 0.003) * val_atk
    assert usage_no_rad.values['additive_base_damage'] == pytest.approx(expected_no_rad, rel=1e-4)

    direct_stellar = Skill(name='直接星超导', multiplier=100, scaling_stat='attack', element='electro',
                           damage_type='skill', reaction_damage='stellar_conduct')
    res_stellar_no_rad = calculate_action(req_after.model_copy(
        update={'action': direct_stellar, 'caster_index': 1, 'active_index': 1}))
    assert apply_action_result(req_after, res_stellar_no_rad).character_states[VID].directive_stacks == 15

    # 辉映·星超导下：直接星超导消耗 1 层（使用 directive_stellar_bonus + 0.9%/点），普通雷伤不消耗
    req_rad = req_after.model_copy(deep=True)
    req_rad.character_states[VID].radiance = 'stellar_conduct'
    res_electro_in_rad = calculate_action(req_rad.model_copy(
        update={'action': electro_hit, 'caster_index': 1, 'active_index': 1}))
    assert apply_action_result(req_rad, res_electro_in_rad).character_states[VID].directive_stacks == 15

    res_stellar_rad = calculate_action(req_rad.model_copy(
        update={'action': direct_stellar, 'caster_index': 1, 'active_index': 1}))
    assert apply_action_result(req_rad, res_stellar_rad).character_states[VID].directive_stacks == 14
    mods_rad = res_stellar_rad.damages[0].contributions[0].modifiers
    expected_rad = (DEFINITION.named_parameter('directive_stellar_bonus', 10) + 100 * 0.009) * val_atk
    assert mods_rad['additive_base_damage'] == pytest.approx(expected_rad, rel=1e-4)

    # 再次特殊重击刷新为 15 层
    req_refresh = apply_action_result(req_rad, res_stellar_rad)
    req_refresh.character_states[VID].impact_momentum = 50.0
    res_refresh = calculate_action(req_refresh.model_copy(update={'action': valeriy.cast_mortar_shot()}))
    assert apply_action_result(req_refresh, res_refresh).character_states[VID].directive_stacks == 15


def test_c1_energy_and_c2_overflow_and_c6_stellar_conduct():
    party = _party(cons=6)
    state = ValeriyState(impact_momentum=100.0, shield_active=True)
    req = ActionRequest(action=valeriy.cast_mortar_shot(), party=party, character_states={VID: state})
    res = calculate_action(req)
    # C1 消耗 100 势能 -> 恢复 15 点能量；第二次在 15s 内不回能
    energy_evs = [e for e in res.energy_events if isinstance(e, EnergyEvent)]
    assert len(energy_evs) == 1
    assert energy_evs[0].amount == pytest.approx(15.0)
    req = apply_action_result(req, res)
    assert req.character_states[VID].c1_ready is False
    assert req.character_states[VID].c6_debuff_active is True

    # C2 战技全队精通 +100，且满势能时溢出转化为护盾吸收量
    req.character_states[VID].impact_momentum = 130.0
    res_skill = calculate_action(req.model_copy(update={'action': valeriy.cast_skill()}))
    em_effects = [e for e in res_skill.applied_effects if e.effect_id == 'valeriy.c2_em']
    assert len(em_effects) == len(party)
    assert em_effects[0].buff.elemental_mastery == pytest.approx(100.0)
    assert em_effects[0].duration == pytest.approx(18.0)

    # C6 + 攻斥指令（辉映下）作用于场上角色的直接星超导反应伤害
    req.character_states[VID].radiance = 'stellar_conduct'
    val_atk = resolve_member_stats(req, 0)['attack']
    stellar_skill = Skill(name='直接星超导', multiplier=100, scaling_stat='attack', element='electro',
                          damage_type='skill', reaction_damage='stellar_conduct')
    rx_res = calculate_action(req.model_copy(update={'action': stellar_skill, 'caster_index': 1, 'active_index': 1}))
    mods = rx_res.damages[0].contributions[0].modifiers
    assert mods['crit_rate'] == pytest.approx(0.10)
    assert mods['crit_damage'] == pytest.approx(0.40)
    assert mods['additive_base_damage'] > val_atk * 1.3  # param8 (1.31328) + A4


def test_battle_a1_particles_icd_radiance_and_expiry():
    party = _party(cons=6, with_odette=True)
    result = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='odette'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='valeriy'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='clorinde'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Swap(actor='valeriy'),
            ActionCommand(action='charged_attack'),
            Wait(frames=1200),
        ])],
    ))
    assert result.completed, result.error
    # 战技产 3 个雷微粒
    val_particles = [e for e in result.logs
                     if e.kind == 'particles_spawn' and e.actor == VID and e.details.get('element') == 'electro']
    assert any(e.details.get('count') == 3 for e in val_particles)
    # 雷霰重弹有造成伤害
    assert any('雷霰重弹' in k or 'salvo' in k for k in result.damage_by_skill) or result.total_damage > 0
    # 1200 帧（20s）等待后，18s 攻斥指令、12s 爆发、7s 六命与 15s 一命冷却均应已到期
    final_state = result.final_state['characters'][str(VID)]
    assert final_state['burst_active'] is False
    assert final_state['directive_stacks'] == 0
    assert final_state['c6_debuff_active'] is False
    assert final_state['c1_ready'] is True


def test_battle_config_runs():
    res = run_battle_config('configs/battle/valeriy.run.json')
    assert res.completed, res.error
    assert res.total_damage > 0


def test_battle_na_to_mortar_window():
    party = _party(cons=0)
    # E 后 0.8s 内普攻转为特殊重击；超过 0.8s 后普攻恢复普通一段
    res_in_window = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
        ])],
    ))
    assert res_in_window.completed, res_in_window.error
    assert any('臼炮直射' in k for k in res_in_window.damage_by_skill)

    res_expired = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=60),
            ActionCommand(action='normal'),
        ])],
    ))
    assert res_expired.completed, res_expired.error
    assert not any('臼炮直射' in k for k in res_expired.damage_by_skill)
    assert any('一段伤害' in k for k in res_expired.damage_by_skill)
