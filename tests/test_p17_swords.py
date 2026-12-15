"""P17 六把三星武器（5 把单手剑 + 1 把双手剑）单元测试与按帧战斗验证。"""
import copy

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.reaction_runtime import observe_reaction_damage
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.dark_iron_sword.definition import passive_summary as darkiron_summary
from gi_simulator.equipment.weapons.dark_iron_sword.mechanics import expire_dark_iron_sword
from gi_simulator.equipment.weapons.dark_iron_sword.validation import validate_passive as validate_darkiron
from gi_simulator.equipment.weapons.fillet_blade.definition import passive_summary as fillet_summary
from gi_simulator.equipment.weapons.fillet_blade.mechanics import expire_fillet_blade, fillet_proc_damage
from gi_simulator.equipment.weapons.fillet_blade.models import FilletBladeInputs
from gi_simulator.equipment.weapons.fillet_blade.validation import validate_passive as validate_fillet
from gi_simulator.equipment.weapons.harbinger_of_dawn.definition import passive_summary as harbinger_summary
from gi_simulator.equipment.weapons.harbinger_of_dawn.validation import validate_passive as validate_harbinger
from gi_simulator.equipment.weapons.lions_roar.definition import passive_summary as lions_roar_summary
from gi_simulator.equipment.weapons.lions_roar.validation import (
    validate_bloodtainted_passive,
    validate_coolsteel_passive,
)
from gi_simulator.equipment.weapons.skyrider_sword.definition import passive_summary as skyrider_summary
from gi_simulator.equipment.weapons.skyrider_sword.mechanics import expire_skyrider_sword
from gi_simulator.equipment.weapons.skyrider_sword.validation import validate_passive as validate_skyrider
from gi_simulator.extensions.registry import equipment
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import Reaction, ReactionDamageBreakdown, ReactionDamageResult
from gi_simulator.models.health import HealthState
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.kaeya.actions import cast_burst as kaeya_burst


def _member(char_key, weapon_key, refinement=1, *, buffs=(), always_proc=False):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement, always_proc=always_proc),
        buffs=list(buffs),
    )


def _action_request(
    party, *, action, caster_index=0, active_index=0, hit=True,
    enemy_auras=None, equipment_inputs=None, hit_equipment_inputs=None, health_states=None,
):
    hit_contexts = None
    if enemy_auras is not None or hit_equipment_inputs is not None:
        hit_contexts = [HitContext(
            enemy_auras=list(enemy_auras) if enemy_auras is not None else None,
            equipment_inputs=hit_equipment_inputs or {},
        )]
    return ActionRequest(
        party=party,
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        hit=hit,
        enemy=Enemy(level=90),
        hit_contexts=hit_contexts,
        equipment_inputs=equipment_inputs or {},
        health_states=health_states or {},
    )


def _damage_math(base_dmg, dmg_bonus_pct, *, enemy_level=90, char_level=90, res=0.10):
    def_mult = (char_level + 100) / ((char_level + 100) + (enemy_level + 100))
    return base_dmg * (1 + dmg_bonus_pct / 100) * def_mult * (1 - res)


# --- 1. 参数、描述校验与注册 ---


def test_r1_to_r5_parameters_and_validation_errors():
    coolsteel = [resolve_weapon_properties(WeaponBuild(key='coolsteel', refinement=r))[3] for r in range(1, 6)]
    assert coolsteel == [[12.0], [15.0], [18.0], [21.0], [24.0]]
    assert lions_roar_summary(coolsteel[0]) == {'damage_bonus': 12.0}

    bloodtainted = [
        resolve_weapon_properties(WeaponBuild(key='bloodtaintedgreatsword', refinement=r))[3]
        for r in range(1, 6)
    ]
    assert bloodtainted == [[12.0], [15.0], [18.0], [21.0], [24.0]]
    assert lions_roar_summary(bloodtainted[0]) == {'damage_bonus': 12.0}

    darkiron = [resolve_weapon_properties(WeaponBuild(key='darkironsword', refinement=r))[3] for r in range(1, 6)]
    assert darkiron == [[20.0], [25.0], [30.0], [35.0], [40.0]]
    assert darkiron_summary(darkiron[0]) == {'attack_percent': 20.0, 'duration': 12}

    fillet = [resolve_weapon_properties(WeaponBuild(key='filletblade', refinement=r))[3] for r in range(1, 6)]
    assert fillet == [[240.0, 15.0], [280.0, 14.0], [320.0, 13.0], [360.0, 12.0], [400.0, 11.0]]
    assert fillet_summary(fillet[0]) == {'damage_from_attack': 240.0, 'cooldown_seconds': 15.0, 'probability': 0.5}

    harbinger = [resolve_weapon_properties(WeaponBuild(key='harbingerofdawn', refinement=r))[3] for r in range(1, 6)]
    assert harbinger == [[14.0], [17.5], [21.0], [24.5], [28.0]]
    assert harbinger_summary(harbinger[0]) == {'crit_rate': 14.0, 'hp_ratio_threshold': 0.9}

    skyrider = [resolve_weapon_properties(WeaponBuild(key='skyridersword', refinement=r))[3] for r in range(1, 6)]
    assert skyrider == [[12.0], [15.0], [18.0], [21.0], [24.0]]
    assert skyrider_summary(skyrider[0]) == {'attack_percent': 12.0, 'duration': 15}

    validators = {
        'coolsteel': validate_coolsteel_passive,
        'bloodtaintedgreatsword': validate_bloodtainted_passive,
        'darkironsword': validate_darkiron,
        'filletblade': validate_fillet,
        'harbingerofdawn': validate_harbinger,
        'skyridersword': validate_skyrider,
    }
    for key, validator in validators.items():
        data = copy.deepcopy(read_weapon_data(key)[0])
        broken_desc = copy.deepcopy(data['r1'])
        broken_desc['description'] = '描述已变更'
        with pytest.raises(ValueError):
            validator(broken_desc, 1)
        broken_vals = copy.deepcopy(data['r1'])
        broken_vals['values'] = []
        with pytest.raises(ValueError):
            validator(broken_vals, 1)

    assert equipment()['weapon:filletblade'].always_proc is True


# --- 2. 冷刃 & 沐浴龙血的剑（附着实时增伤） ---


@pytest.mark.parametrize(('refinement', 'expected_bonus'), [(1, 12.0), (5, 24.0)])
def test_coolsteel_aura_conditions_and_off_field(refinement, expected_bonus):
    party = [_member('kaeya', 'coolsteel', refinement=refinement)]
    skill = Skill(name='平砍', multiplier=100.0, element=Element.NONE, damage_type='normal')
    atk = resolve_member_stats(_action_request(party, action=skill), 0)['attack']

    for auras in ({'hydro': 1.0}, {'cryo': 1.0}, {'frozen': 1.0}, {'hydro': 1.0, 'electro': 1.0}):
        res = calculate_action(_action_request(party, action=skill, active_index=0, enemy_auras=auras))
        assert res.damages[0].non_critical == pytest.approx(_damage_math(atk, expected_bonus))

    # 不限前后台
    off_field_res = calculate_action(_action_request(
        [_member('kaeya', 'coolsteel', refinement=refinement), _member('amber', 'favoniuswarbow')],
        action=skill, caster_index=0, active_index=1, enemy_auras={'cryo': 1.0},
    ))
    assert off_field_res.damages[0].non_critical == pytest.approx(_damage_math(atk, expected_bonus))

    # 无附着或火附着不触发（冻结按 gcsim 算作冰元素影响，见上）
    for auras in (None, {}, {'pyro': 1.0}):
        res = calculate_action(_action_request(party, action=skill, enemy_auras=auras))
        assert res.damages[0].non_critical == pytest.approx(_damage_math(atk, 0.0))


@pytest.mark.parametrize(('refinement', 'expected_bonus'), [(1, 12.0), (5, 24.0)])
def test_bloodtainted_greatsword_aura_conditions(refinement, expected_bonus):
    party = [_member('diluc', 'bloodtaintedgreatsword', refinement=refinement)]
    skill = Skill(name='重斩', multiplier=100.0, element=Element.PYRO, damage_type='skill')
    atk = resolve_member_stats(_action_request(party, action=skill), 0)['attack']

    for auras in ({'pyro': 1.0}, {'electro': 1.0}, {'burning': 1.0, 'dendro': 1.0}):
        res = calculate_action(_action_request(party, action=skill, enemy_auras=auras))
        assert res.damages[0].non_critical == pytest.approx(_damage_math(atk, expected_bonus))

    for auras in (None, {}, {'hydro': 1.0}, {'cryo': 1.0}):
        res = calculate_action(_action_request(party, action=skill, enemy_auras=auras))
        assert res.damages[0].non_critical == pytest.approx(_damage_math(atk, 0.0))


# --- 3. 暗铁剑（触发特定反应 +ATK%，12s，720 帧） ---


@pytest.mark.parametrize(('refinement', 'expected_atk_pct'), [(1, 20.0), (5, 40.0)])
def test_dark_iron_sword_reactions_and_off_field(refinement, expected_atk_pct):
    party = [_member('keqing', 'darkironsword', refinement=refinement), _member('kaeya', 'coolsteel')]
    keqing_id = party[0].character.id
    skill = Skill(name='剑击', multiplier=100.0, element=Element.ELECTRO, damage_type='normal')
    base_req = _action_request(party, action=skill)
    ref_party = [_member('keqing', 'darkironsword', refinement=refinement, buffs=[Buff(name='ref', attack_percent=expected_atk_pct)]), _member('kaeya', 'coolsteel')]
    expected_atk = resolve_member_stats(_action_request(ref_party, action=skill), 0)['attack']

    # 在场触发各目标反应均激活
    target_events = [
        ReactionEvent(source_id=keqing_id, reaction=Reaction.OVERLOADED, elements=(Element.PYRO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.SUPERCONDUCT, elements=(Element.CRYO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.STELLAR_CONDUCT, elements=(Element.CRYO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.ELECTRO_CHARGED, elements=(Element.HYDRO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.LUNAR_CHARGED, elements=(Element.HYDRO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.QUICKEN, elements=(Element.DENDRO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.AGGRAVATE, elements=(Element.DENDRO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.HYPERBLOOM, elements=(Element.DENDRO, Element.HYDRO, Element.ELECTRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.SWIRL, elements=(Element.ANEMO, Element.ELECTRO)),
    ]
    for ev in target_events:
        res = record_combat_events(_action_request(party, action=skill, active_index=0), [ev])
        after = apply_action_result(base_req, res)
        assert after.equipment_states[keqing_id].effects['weapon:darkironsword'].active is True
        stats_after = resolve_member_stats(after, 0)
        assert stats_after['attack'] == pytest.approx(expected_atk)

    # 非目标反应（火扩散、蒸发）不触发
    for ev in (
        ReactionEvent(source_id=keqing_id, reaction=Reaction.SWIRL, elements=(Element.ANEMO, Element.PYRO)),
        ReactionEvent(source_id=keqing_id, reaction=Reaction.VAPORIZE, elements=(Element.PYRO, Element.HYDRO)),
    ):
        res = record_combat_events(_action_request(party, action=skill, active_index=0), [ev])
        after = apply_action_result(base_req, res)
        assert after.equipment_states == {}

    # 后台不触发
    off_req = _action_request(party, action=skill, caster_index=0, active_index=1)
    off_res = record_combat_events(
        off_req,
        [ReactionEvent(source_id=keqing_id, reaction=Reaction.AGGRAVATE, elements=(Element.DENDRO, Element.ELECTRO))],
    )
    assert apply_action_result(base_req, off_res).equipment_states == {}

    # 显式到期
    active_req = apply_action_result(
        base_req,
        record_combat_events(_action_request(party, action=skill, active_index=0), [target_events[0]]),
    )
    expired_req = expire_dark_iron_sword(active_req, keqing_id)
    assert expired_req.equipment_states[keqing_id].effects['weapon:darkironsword'].active is False


def test_dark_iron_sword_duration_boundary_and_refresh_in_battle():
    # 刻晴 skill 触发超激化激活 720 帧（第 720 帧仍生效，第 721 帧失效）
    party = [_member('keqing', 'darkironsword', refinement=5), _member('collei', 'favoniuswarbow')]
    # 第 0 帧柯莱 skill 挂草，切刻晴第 1 段普攻/skill 触发原激化
    out = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='collei'),
            ActionCommand(actor='collei', action='skill'),
            Swap(actor='keqing'),
            ActionCommand(actor='keqing', action='skill'),
            Wait(frames=720),
        ])],
    ))
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'darkironsword.atk')
    expire = next(e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'darkironsword.atk')
    assert expire == start + 721


# --- 4. 吃虎鱼刀（50% 概率物理伤害 + 冷却） ---


@pytest.mark.parametrize(('refinement', 'expected_mult', 'expected_cd'), [(1, 240.0, 15.0), (5, 400.0, 11.0)])
def test_fillet_blade_proc_conditions_and_explicit_inputs(refinement, expected_mult, expected_cd):
    party = [_member('keqing', 'filletblade', refinement=refinement), _member('kaeya', 'coolsteel')]
    keqing_id = party[0].character.id
    skill = Skill(name='剑击', multiplier=100.0, element=Element.NONE, damage_type='normal')
    base_req = _action_request(party, action=skill)

    # 概率失败不触发、不进冷却
    fail_req = _action_request(
        party, action=skill,
        hit_equipment_inputs={keqing_id: {'weapon:filletblade': FilletBladeInputs(proc=False)}},
    )
    fail_res = calculate_action(fail_req)
    assert fail_res.state_events == []

    # 概率成功触发并进入冷却
    ok_req = _action_request(
        party, action=skill,
        hit_equipment_inputs={keqing_id: {'weapon:filletblade': FilletBladeInputs(proc=True)}},
    )
    ok_res = calculate_action(ok_req)
    assert [(e.key, e.duration) for e in ok_res.state_events] == [
        ('filletblade.cooldown', expected_cd),
        ('filletblade.proc', None),
    ]
    after = apply_action_result(base_req, ok_res)
    assert after.equipment_states[keqing_id].effects['weapon:filletblade'].icd_ready is False

    # 冷却中不触发
    cd_res = calculate_action(_action_request(
        after.party, action=skill,
        hit_equipment_inputs={keqing_id: {'weapon:filletblade': FilletBladeInputs(proc=True)}},
    ).model_copy(update={'equipment_states': after.equipment_states}))
    assert cd_res.state_events == []

    # 冷却显式到期恢复
    ready_req = expire_fillet_blade(after, keqing_id)
    assert ready_req.equipment_states[keqing_id].effects['weapon:filletblade'].icd_ready is True

    # 零伤害命中不触发
    zero_skill = Skill(name='零伤', multiplier=0.0, element=Element.NONE, damage_type='normal')
    zero_res = calculate_action(_action_request(
        party, action=zero_skill,
        hit_equipment_inputs={keqing_id: {'weapon:filletblade': FilletBladeInputs(proc=True)}},
    ))
    assert zero_res.state_events == []

    # 后台不触发
    off_res = calculate_action(_action_request(
        party, action=skill, caster_index=0, active_index=1,
        hit_equipment_inputs={keqing_id: {'weapon:filletblade': FilletBladeInputs(proc=True)}},
    ))
    assert off_res.state_events == []

    # 剧变反应伤害（on_reaction_damage）也能触发
    reaction_req = _action_request(
        party, action=skill,
        equipment_inputs={keqing_id: {'weapon:filletblade': FilletBladeInputs(proc=True)}},
    )
    reaction_result = ReactionDamageResult(
        non_critical=1200.0,
        critical=1200.0,
        expected=1200.0,
        effective_crit_rate=0.0,
        effective_crit_damage=0.0,
        contributions=[],
        breakdown=ReactionDamageBreakdown(
            reaction=Reaction.OVERLOADED,
            origin='indirect',
            element=Element.PYRO,
            reaction_multiplier=1.0,
            weights=[1.0],
        ),
    )
    reaction_effects = ActionEffects()
    observe_reaction_damage(reaction_req, keqing_id, reaction_result, reaction_effects)
    assert [(e.key, e.duration) for e in reaction_effects.state_events] == [
        ('filletblade.cooldown', expected_cd),
        ('filletblade.proc', None),
    ]

    # 伤害倍率
    assert fillet_proc_damage(party[0].weapon).multiplier == pytest.approx(expected_mult / 100)


@pytest.mark.parametrize(('wait', 'second_hit', 'procs_expected'), [(641, 670, [11]), (642, 671, [11, 672])])
def test_fillet_blade_cooldown_boundary_in_battle(wait, second_hit, procs_expected):
    # R5 冷却 11 秒（660 帧）：第 10 帧命中触发，第 670 帧仍在冷却（gcsim Expiry() < f），第 671 帧就绪
    party = [_member('keqing', 'filletblade', refinement=5, always_proc=True)]
    out = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=wait),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=60),
        ])],
    ))
    assert out.completed, out.error
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('skill') != '吃虎鱼刀·决']
    procs = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '吃虎鱼刀·决']
    assert hits == [10, second_hit]
    assert procs == procs_expected


def test_fillet_blade_reaction_damage_uses_battle_roll():
    # 按帧战斗：命中判定失败后，同一段触发的超载伤害用预抽的判定结果，不会因缺少逐段输入而中断
    party = [_member('bennett', 'skywardblade'), _member('keqing', 'filletblade', refinement=5)]
    request = BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='bennett', action='skill'),
            Swap(actor='keqing'),
            ActionCommand(actor='keqing', action='skill'),
            Wait(frames=60),
        ])],
    )
    outcomes = set()
    for seed in range(12):
        out = simulate_battle(request.model_copy(update={'seed': seed}))
        assert out.completed, out.error
        overload = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('skill') == 'overloaded']
        procs = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '吃虎鱼刀·决']
        assert len(overload) == 1
        outcomes.add(tuple(p - overload[0] for p in procs))
    # 有的种子命中判定成功（技能命中后 1 帧），有的由超载伤害触发（同样 1 帧后），有的两者都失败
    assert outcomes == {(1,), ()}


# --- 5. 黎明神剑（HP > 90% 暴击率提升） ---


@pytest.mark.parametrize(('refinement', 'expected_cr'), [(1, 14.0), (5, 28.0)])
def test_harbinger_of_dawn_hp_threshold(refinement, expected_cr):
    party = [_member('kaeya', 'harbingerofdawn', refinement=refinement)]
    kaeya_id = party[0].character.id
    skill = Skill(name='平砍', multiplier=100.0, element=Element.NONE, damage_type='normal')
    base_cr = resolve_member_stats(_action_request(party, action=skill), 0)['crit_rate']

    # 95% (> 90%) 生效
    above = resolve_member_stats(_action_request(
        party, action=skill, health_states={kaeya_id: HealthState(current=9500.0, maximum=10000.0)},
    ), 0)['crit_rate']
    assert above == pytest.approx(base_cr)

    # 恰好 90%（不严格高于）不生效；89% 不生效
    for cur in (9000.0, 8900.0):
        low = resolve_member_stats(_action_request(
            party, action=skill, health_states={kaeya_id: HealthState(current=cur, maximum=10000.0)},
        ), 0)['crit_rate']
        assert low == pytest.approx(base_cr - expected_cr / 100)


def test_harbinger_of_dawn_heal_crossing_in_battle():
    # 凯亚 0.65 血量开场，班尼特开大治疗越过 90% 后暴击率提升
    party = [
        _member('kaeya', 'harbingerofdawn', refinement=5),
        _member('bennett', 'skywardblade', refinement=1, buffs=[Buff(name='hp', hp_percent=150.0, healing_bonus=50.0)]),
    ]
    kaeya_id = party[0].character.id
    kaeya_hp = resolve_member_stats(_action_request(party, action=Skill(name='t', multiplier=100.0, element=Element.NONE)), 0)['hp']
    out = simulate_battle(BattleRequest(
        party=party,
        health_states={kaeya_id: HealthState(current=kaeya_hp * 0.65, maximum=kaeya_hp)},
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='kaeya', action='normal_attack_1'),
            Swap(actor='bennett'),
            ActionCommand(actor='bennett', action='burst'),
            Swap(actor='kaeya'),
            Wait(frames=130),
            ActionCommand(actor='kaeya', action='normal_attack_1'),
        ])],
    ))
    assert out.completed, out.error
    kaeya_hits = [e for e in out.logs if e.kind == 'damage' and e.actor == kaeya_id]
    assert len(kaeya_hits) == 2
    assert '黎明神剑·激励' not in [u['name'] for u in kaeya_hits[0].details['buff_usages']]
    assert '黎明神剑·激励' in [u['name'] for u in kaeya_hits[1].details['buff_usages']]


# --- 6. 飞天御剑（在场爆发 +ATK%，15s，900 帧） ---


@pytest.mark.parametrize(('refinement', 'expected_atk_pct'), [(1, 12.0), (5, 24.0)])
def test_skyrider_sword_burst_cast_and_off_field(refinement, expected_atk_pct):
    party = [_member('kaeya', 'skyridersword', refinement=refinement), _member('amber', 'favoniuswarbow')]
    kaeya_id = party[0].character.id
    burst_action = kaeya_burst()
    normal_skill = Skill(name='平砍', multiplier=100.0, element=Element.NONE, damage_type='normal')
    base_req = _action_request(party, action=normal_skill)
    ref_party = [_member('kaeya', 'skyridersword', refinement=refinement, buffs=[Buff(name='ref', attack_percent=expected_atk_pct)]), _member('amber', 'favoniuswarbow')]
    expected_atk = resolve_member_stats(_action_request(ref_party, action=normal_skill), 0)['attack']

    # 非爆发不触发
    assert apply_action_result(base_req, calculate_action(base_req)).equipment_states == {}

    # 后台爆发不触发
    off_res = calculate_action(_action_request(party, action=burst_action, caster_index=0, active_index=1))
    assert apply_action_result(base_req, off_res).equipment_states == {}

    # 在场爆发立即触发并影响本段爆发自身
    burst_res = calculate_action(_action_request(party, action=burst_action, caster_index=0, active_index=0))
    after = apply_action_result(base_req, burst_res)
    assert after.equipment_states[kaeya_id].effects['weapon:skyridersword'].active is True
    stats_after = resolve_member_stats(after, 0)
    assert stats_after['attack'] == pytest.approx(expected_atk)

    # 显式到期
    expired = expire_skyrider_sword(after, kaeya_id)
    assert expired.equipment_states[kaeya_id].effects['weapon:skyridersword'].active is False


def test_skyrider_sword_duration_boundary_in_battle():
    party = [_member('kaeya', 'skyridersword', refinement=5)]
    out = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=920),
        ])],
    ))
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'skyridersword.atk')
    expire = next(e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'skyridersword.atk')
    assert expire == start + 901
