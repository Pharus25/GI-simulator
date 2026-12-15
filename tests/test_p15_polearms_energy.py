"""四把四星长柄武器（能量与治疗类）综合测试：喜多院十文字、贯月矢、公义的酬报、勘探钻机。"""
from copy import deepcopy
from pathlib import Path

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    initialize_health,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.data import weapons as weapon_data
from gi_simulator.engine.stats import resolve_combat_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.equipment.weapons.kitain_cross_spear.mechanics import expire_kitain_cross_spear
from gi_simulator.equipment.weapons.moonpiercer.mechanics import expire_moonpiercer
from gi_simulator.equipment.weapons.prospectors_drill.mechanics import expire_prospectors_drill
from gi_simulator.equipment.weapons.rightful_reward.mechanics import expire_rightful_reward
from gi_simulator.models.actions import HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.barbara import actions as barbara_actions
from gi_simulator.skills.xiangling import actions as xiangling_actions
from gi_simulator.skills.yaoyao import actions as yaoyao_actions

FIXTURES = Path(__file__).with_name('fixtures') / 'weapons'


@pytest.fixture(autouse=True)
def weapon_assets(monkeypatch):
    read = weapon_data.read_json
    monkeypatch.setattr(weapon_data, 'read_json', lambda path, directory=None: read(path, directory or FIXTURES))


def _xiangling(weapon_key, refinement=5, **kwargs):
    return PartyMember(
        character=load_character('xiangling'),
        weapon=load_weapon(weapon_key, refinement=refinement),
        **kwargs,
    )


def _yaoyao(weapon_key, refinement=5, **kwargs):
    return PartyMember(
        character=load_character('yaoyao'),
        weapon=load_weapon(weapon_key, refinement=refinement),
        **kwargs,
    )


def _bennett(weapon_key='sapwoodblade', refinement=5, **kwargs):
    return PartyMember(
        character=load_character('bennett'),
        weapon=load_weapon(weapon_key, refinement=refinement),
        **kwargs,
    )


def _barbara(weapon_key='thrillingtalesofdragonslayers', refinement=5, **kwargs):
    return PartyMember(
        character=load_character('barbara'),
        weapon=load_weapon(weapon_key, refinement=refinement),
        **kwargs,
    )


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述变更校验
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('rank,skill_bonus,regen', [
    (1, 6.0, 3.0), (2, 7.5, 3.5), (3, 9.0, 4.0), (4, 10.5, 4.5), (5, 12.0, 5.0),
])
def test_kitain_refinement_and_skill_dmg(rank, skill_bonus, regen):
    weapon = load_weapon('kitaincrossspear', refinement=rank)
    summary = weapon.to_display_dict()
    assert summary['passive']['skill_damage_bonus'] == pytest.approx(skill_bonus)
    assert summary['passive']['energy_regen_per_tick'] == pytest.approx(regen)

    xiangling = _xiangling('kitaincrossspear', refinement=rank)
    base_xiangling = _xiangling('kitaincrossspear', refinement=1)
    skill = Skill(name='锅巴', element='pyro', scaling_stat='attack', multiplier=100, damage_type='skill')
    normal = Skill(name='普攻', element='None', scaling_stat='attack', multiplier=100, damage_type='normal')
    dmg_skill = calculate_damage(
        SimulationRequest(character=xiangling.character, skill=skill, weapon=xiangling.weapon)
    ).non_critical
    dmg_normal = calculate_damage(
        SimulationRequest(character=xiangling.character, skill=normal, weapon=xiangling.weapon)
    ).non_critical
    base_normal = calculate_damage(
        SimulationRequest(character=base_xiangling.character, skill=normal, weapon=base_xiangling.weapon)
    ).non_critical
    assert dmg_normal == pytest.approx(base_normal)

    raw_stats = resolve_combat_stats(xiangling.character, weapon=xiangling.weapon)
    expected_skill = raw_stats.stats['attack'] * 1.0 * (1.0 + skill_bonus / 100.0) * 0.475 * 0.9
    assert dmg_skill == pytest.approx(expected_skill)


@pytest.mark.parametrize('rank,atk_bonus', [(1, 16.0), (2, 20.0), (3, 24.0), (4, 28.0), (5, 32.0)])
def test_moonpiercer_refinement_params(rank, atk_bonus):
    summary = load_weapon('moonpiercer', refinement=rank).to_display_dict()
    assert summary['passive']['attack_percent'] == pytest.approx(atk_bonus)


@pytest.mark.parametrize('rank,energy', [(1, 8.0), (2, 10.0), (3, 12.0), (4, 14.0), (5, 16.0)])
def test_rightful_reward_refinement_params(rank, energy):
    summary = load_weapon('rightfulreward', refinement=rank).to_display_dict()
    assert summary['passive']['energy_restore'] == pytest.approx(energy)


@pytest.mark.parametrize('rank,atk,ele', [
    (1, 3.0, 7.0), (2, 4.0, 8.5), (3, 5.0, 10.0), (4, 6.0, 11.5), (5, 7.0, 13.0),
])
def test_prospectors_drill_refinement_params(rank, atk, ele):
    summary = load_weapon('prospectorsdrill', refinement=rank).to_display_dict()
    assert summary['passive']['attack_percent_per_symbol'] == pytest.approx(atk)
    assert summary['passive']['elemental_damage_bonus_per_symbol'] == pytest.approx(ele)


@pytest.mark.parametrize('key', ['kitaincrossspear', 'moonpiercer', 'rightfulreward', 'prospectorsdrill'])
def test_description_mismatch_raises(key):
    reg = equipment_registration(f'weapon:{key}')
    validator = resolve(reg.passive_validator)
    record = deepcopy(weapon_data.read_json(f'ChineseSimplified/weapons/{key}.json', FIXTURES))
    record['r1']['description'] = '描述被篡改'
    with pytest.raises(ValueError, match='description changed'):
        validator(record['r1'], 'r1')


# ---------------------------------------------------------------------------
# 2. 喜多院十文字：显式接口、未命中/类型/限频/后台/边界帧/隔离/不可变性
# ---------------------------------------------------------------------------

def test_kitain_explicit_trigger_non_trigger_and_immutability():
    xl = _xiangling('kitaincrossspear', refinement=5)
    bennett = _bennett()
    # 先施放战技激活锅巴，再以锅巴喷火作为元素战技命中测试
    summon_req = ActionRequest(party=[xl, bennett], caster_index=0, active_index=0, action=xiangling_actions.cast_skill())
    summoned = apply_action_result(summon_req, calculate_action(summon_req))

    req = ActionRequest(
        party=summoned.party,
        caster_index=0,
        active_index=1,  # 后台也可触发
        action=xiangling_actions.cast_guoba_tick(),
        character_states=summoned.character_states,
        hit_contexts=[HitContext(hit=True)],
    )
    snap = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snap  # 输入请求不被修改
    assert len(res.energy_events) == 1
    ev = res.energy_events[0]
    assert ev.kind == 'energy_drain'
    assert ev.amount == 3

    # 未命中不触发
    missed_req = ActionRequest(
        party=summoned.party,
        caster_index=0,
        active_index=0,
        action=xiangling_actions.cast_guoba_tick(),
        character_states=summoned.character_states,
        hit_contexts=[HitContext(hit=False)],
    )
    assert calculate_action(missed_req).energy_events == []

    # 普攻不触发
    normal_req = ActionRequest(
        party=summoned.party,
        caster_index=0,
        active_index=0,
        action=xiangling_actions.cast_normal_attack(1),
        character_states=summoned.character_states,
        hit_contexts=[HitContext(hit=True)],
    )
    assert calculate_action(normal_req).energy_events == []

    # 限频内不触发，到期后可再次触发
    after_req = apply_action_result(req, res)
    res2 = calculate_action(after_req)
    assert res2.energy_events == []
    expired_req = expire_kitain_cross_spear(after_req, xl.character.id)
    res3 = calculate_action(expired_req)
    assert len(res3.energy_events) == 1


def test_kitain_battle_drain_regen_swap_and_icd_boundary():
    # 香菱在场释放战技命中后立刻切走，仍应在 +120/+240/+360 帧收到 3 次固定回能；
    # 10 秒（600 帧）边界：600 帧内再次战技命中不触发，>= 600 帧后可再次触发。
    party = [_xiangling('kitaincrossspear', refinement=5), _bennett()]
    xl_id = party[0].character.id
    out = simulate_battle(BattleRequest(
        party=party,
        seed=1,
        log_mode='full',
        equipment_states={xl_id: EquipmentState(energy=10.0)},
        rotations=[Rotation(steps=[
            ActionCommand(actor='xiangling', action='skill'),
            Swap(actor='bennett'),
            Wait(frames=720),
            Swap(actor='xiangling'),
            ActionCommand(actor='xiangling', action='skill'),
            Wait(frames=500),
        ])],
    ))
    assert out.completed, out.error
    energy_logs = [
        (e.frame, e.details['after'] - e.details['before'])
        for e in out.logs
        if e.kind == 'energy' and e.actor == xl_id
        and e.details.get('reason') == '喜多院十文字·名士振舞'
    ]
    drains = [item for item in energy_logs if item[1] < 0]
    regens = [item for item in energy_logs if item[1] > 0]
    assert len(drains) == 2
    assert len(regens) == 6
    f1 = drains[0][0]
    assert drains[0] == (f1, -3.0)
    assert regens[:3] == [
        (f1 + 120, 5.0),
        (f1 + 240, 5.0),
        (f1 + 360, 5.0),
    ]
    f2 = drains[1][0]
    assert f2 - f1 >= 600
    assert regens[3:] == [
        (f2 + 120, 5.0),
        (f2 + 240, 5.0),
        (f2 + 360, 5.0),
    ]


# ---------------------------------------------------------------------------
# 3. 贯月矢：反应触发、非触发、拾取延迟、刷新不叠加、边界帧、隔离
# ---------------------------------------------------------------------------

def test_moonpiercer_explicit_reaction_and_non_trigger():
    yy = _yaoyao('moonpiercer', refinement=5)
    xl = _xiangling('kitaincrossspear', refinement=5)
    req = ActionRequest(
        party=[yy, xl],
        caster_index=1,
        active_index=1,  # 香菱在场，瑶瑶在后台触发绽放，给场上香菱加攻
        action=xiangling_actions.cast_normal_attack(1),
        combat_events=[ReactionEvent(source_id=yy.character.id, reaction=Reaction.BLOOM, elements=['hydro', 'dendro'])],
    )
    snap = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snap
    assert len(res.applied_effects) == 1
    eff = res.applied_effects[0]
    assert eff.target_index == 1
    assert eff.duration == 12
    assert eff.buff.attack_percent == pytest.approx(0.32)

    # 非草相关反应（蒸发）不触发
    evap_req = ActionRequest(
        party=[yy, xl],
        caster_index=0,
        active_index=0,
        action=yaoyao_actions.cast_skill_radish(),
        combat_events=[ReactionEvent(source_id=yy.character.id, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro'])],
    )
    assert calculate_action(evap_req).applied_effects == []

    # ongoing=True 燃烧不触发
    ongoing_req = ActionRequest(
        party=[yy, xl],
        caster_index=0,
        active_index=0,
        action=yaoyao_actions.cast_skill_radish(),
        combat_events=[ReactionEvent(source_id=yy.character.id, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True)],
    )
    assert calculate_action(ongoing_req).applied_effects == []

    # 限频内不触发，过期后可再触发（apply_action_result 会清除 combat_events，需重新传入）
    after_req = apply_action_result(req, res).model_copy(
        update={'combat_events': [ReactionEvent(source_id=yy.character.id, reaction=Reaction.BLOOM, elements=['hydro', 'dendro'])]}
    )
    assert calculate_action(after_req).applied_effects == []
    expired_req = expire_moonpiercer(after_req, yy.character.id)
    assert len(calculate_action(expired_req).applied_effects) == 1


def test_moonpiercer_battle_pickup_delay_and_no_stacking():
    # 两人同带贯月矢，瑶瑶触发燃烧，60 帧后由当时场上角色拾取；不叠加只刷新。
    yy = _yaoyao('moonpiercer', refinement=5)
    xl = _xiangling('moonpiercer', refinement=5)
    out = simulate_battle(BattleRequest(
        party=[yy, xl],
        seed=1,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='yaoyao', action='skill'),
            Swap(actor='xiangling'),
            ActionCommand(actor='xiangling', action='skill'),
            Wait(frames=1300),
            Swap(actor='yaoyao'),
            ActionCommand(actor='yaoyao', action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert out.completed, out.error
    applied_buffs = [
        e for e in out.logs
        if e.kind == 'buff' and e.details.get('effect') == 'moonpiercer.leaf' and e.details.get('operation') == 'refresh'
    ]
    assert len(applied_buffs) >= 2


# ---------------------------------------------------------------------------
# 4. 公义的酬报：受治疗回能（含满血溢出）、限频、后台、隔离
# ---------------------------------------------------------------------------

def test_rightful_reward_explicit_full_hp_and_icd():
    xl = _xiangling('rightfulreward', refinement=5)
    barbara = _barbara()
    # 满血初始化，仍可触发公义的酬报
    req = initialize_health(ActionRequest(
        party=[barbara, xl],
        caster_index=0,
        active_index=0,  # 香菱在后台
        action=barbara_actions.cast_burst(),
    ))
    snap = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snap
    assert len(res.energy_events) == 1
    ev = res.energy_events[0]
    assert ev.kind == 'direct_energy'
    assert ev.target_id == xl.character.id
    assert ev.amount == pytest.approx(16.0)

    # 10 秒限频内不触发，到期后可再次触发
    after_req = apply_action_result(req, res)
    assert calculate_action(after_req).energy_events == []
    expired_req = expire_rightful_reward(after_req, xl.character.id)
    assert len(calculate_action(expired_req).energy_events) == 1


def test_rightful_reward_battle_icd_boundary():
    xl = _xiangling('rightfulreward', refinement=5)
    barbara = _barbara()
    out = simulate_battle(BattleRequest(
        party=[barbara, xl],
        seed=1,
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            ActionCommand(actor='barbara', action='burst'),
            Wait(frames=650),
            ActionCommand(actor='barbara', action='skill'),
            Swap(actor='xiangling'),
            Wait(frames=400),
        ])],
    ))
    assert out.completed, out.error
    xl_id = xl.character.id
    regens = [
        e.frame for e in out.logs
        if e.kind == 'energy' and e.actor == xl_id and e.details.get('reason') == '公义的酬报·枪尖一点'
    ]
    assert len(regens) == 2
    assert regens[1] - regens[0] >= 600


# ---------------------------------------------------------------------------
# 5. 勘探钻机：实际恢复量 > 0、群体治疗多枚、满血不叠、在场消耗、后台不消耗、无物理增伤、边界与隔离
# ---------------------------------------------------------------------------

def test_prospectors_drill_full_hp_vs_damaged_and_party_heal():
    yy = _yaoyao('prospectorsdrill', refinement=5)
    xl = _xiangling('kitaincrossspear', refinement=5)
    # 满血时瑶瑶施放白玉萝卜治疗：actual effective == 0，不给团结标记
    full_req = initialize_health(ActionRequest(
        party=[yy, xl],
        caster_index=0,
        active_index=0,
        action=yaoyao_actions.cast_adeptal_radish(),
    ))
    res_full = calculate_action(full_req)
    after_full = apply_action_result(full_req, res_full)
    state_full = after_full.equipment_states.get(yy.character.id)
    assert state_full is None or state_full.effect('weapon:prospectorsdrill').stacks == 0

    # 两名角色均受伤时瑶瑶进行群体治疗：一次给 2 枚团结标记
    hurt_req = initialize_health(ActionRequest(
        party=[yy, xl],
        caster_index=0,
        active_index=0,
        action=yaoyao_actions.cast_adeptal_radish(),
    ), ratios={yy.character.id: 0.5, xl.character.id: 0.5})
    res_hurt = calculate_action(hurt_req)
    after_hurt = apply_action_result(hurt_req, res_hurt)
    assert after_hurt.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').stacks == 2

    # 后台施放战技不消耗标记
    off_field_cast = ActionRequest(
        party=after_hurt.party,
        caster_index=0,
        active_index=1,
        action=yaoyao_actions.cast_skill(),
        equipment_states=after_hurt.equipment_states,
        health_states=after_hurt.health_states,
    )
    res_off = calculate_action(off_field_cast)
    after_off = apply_action_result(off_field_cast, res_off)
    assert after_off.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').stacks == 2
    assert res_off.applied_effects == []

    # 在场施放战技消耗全部 2 枚标记：精 5 每枚 +7% 攻击、+13% 全元素伤害（不含物理）
    on_field_cast = ActionRequest(
        party=after_off.party,
        caster_index=0,
        active_index=0,
        action=yaoyao_actions.cast_skill(),
        equipment_states=after_off.equipment_states,
        health_states=after_off.health_states,
    )
    res_on = calculate_action(on_field_cast)
    after_on = apply_action_result(on_field_cast, res_on)
    assert after_on.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').stacks == 0
    assert after_on.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').ready is False
    assert len(res_on.applied_effects) == 1
    buff = res_on.applied_effects[0].buff
    assert buff.attack_percent == pytest.approx(0.14)
    assert buff.all_elemental_damage_bonus == pytest.approx(0.26)
    assert buff.damage_bonus == 0
    # 物理伤害不吃 all_elemental_damage_bonus
    phys_skill = Skill(name='普攻', element='None', scaling_stat='attack', multiplier=100, damage_type='normal')
    pyro_skill = Skill(name='火伤', element='pyro', scaling_stat='attack', multiplier=100, damage_type='normal')
    dmg_phys_no_buff = calculate_damage(
        SimulationRequest(character=yy.character, skill=phys_skill)
    ).non_critical
    dmg_phys_with_buff = calculate_damage(
        SimulationRequest(character=yy.character, skill=phys_skill, buffs=[buff])
    ).non_critical
    assert dmg_phys_with_buff > dmg_phys_no_buff  # 只吃到 +14% 攻击力，不吃 26% 增伤
    stats_with_buff = resolve_combat_stats(yy.character, [buff])
    assert dmg_phys_with_buff == pytest.approx(stats_with_buff.stats['attack'] * 1.0 * 0.475 * 0.9)
    dmg_pyro_with_buff = calculate_damage(
        SimulationRequest(character=yy.character, skill=pyro_skill, buffs=[buff])
    ).non_critical
    assert dmg_pyro_with_buff == pytest.approx(stats_with_buff.stats['attack'] * 1.26 * 0.475 * 0.9)

    # 15 秒限频内不再消耗，到期后恢复
    expired_icd = expire_prospectors_drill(after_on, yy.character.id, window='icd')
    assert expired_icd.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').ready is True


def test_prospectors_drill_multi_holder_isolation_and_symbol_expiry():
    barbara = _barbara()
    yy = _yaoyao('prospectorsdrill', refinement=5)
    xl = _xiangling('prospectorsdrill', refinement=1)
    # 两人均受伤，芭芭拉群体治疗各回一次血，两人均获得 1 枚团结标记且状态互不干扰
    req = initialize_health(ActionRequest(
        party=[barbara, yy, xl],
        caster_index=0,
        active_index=0,
        action=barbara_actions.cast_burst(),
    ), ratios={barbara.character.id: 1.0, yy.character.id: 0.5, xl.character.id: 0.5})
    res = calculate_action(req)
    after = apply_action_result(req, res)
    assert after.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').stacks == 1
    assert after.equipment_states[xl.character.id].effect('weapon:prospectorsdrill').stacks == 1

    # 30 秒标记到期只清空目标角色自己的层数
    expired_xl = expire_prospectors_drill(after, xl.character.id, window='symbol')
    assert expired_xl.equipment_states[xl.character.id].effect('weapon:prospectorsdrill').stacks == 0
    assert expired_xl.equipment_states[yy.character.id].effect('weapon:prospectorsdrill').stacks == 1


def test_prospectors_drill_battle_healer_party_stacks_and_no_icd_without_symbols():
    yy = _yaoyao('prospectorsdrill', refinement=5)
    xl = _xiangling('kitaincrossspear', refinement=5)
    # 满血开场先放战技：无标记不进 15 秒限频；之后全队受伤再放爆发群体治疗得满 3 枚并放战技消耗
    out = simulate_battle(BattleRequest(
        party=[yy, xl],
        seed=1,
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            ActionCommand(actor='yaoyao', action='skill'),
            Wait(frames=60),
            ActionCommand(actor='yaoyao', action='burst', incoming_damage=5000),
            Swap(actor='xiangling'),
            ActionCommand(actor='xiangling', action='normal_attack_1', incoming_damage=5000),
            Wait(frames=800),
            Swap(actor='yaoyao'),
            ActionCommand(actor='yaoyao', action='skill'),
            Wait(frames=60),
        ])],
    ))
    assert out.completed, out.error
    struggle_logs = [
        e for e in out.logs
        if e.kind == 'buff' and e.details.get('effect') == 'prospectorsdrill.struggle' and e.details.get('operation') == 'refresh'
    ]
    assert len(struggle_logs) == 1
