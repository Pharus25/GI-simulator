"""P15 法器第二批 B（忍冬之果、白辰之环、盈满之实、流浪的晚星、纯水流华）单元测试。"""
import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    HealthState,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    load_weapon,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.catalog.characters import (
    BARBARA,
    BENNETT,
    FISCHL,
    LISA,
    MONA,
    NAHIDA,
    SUCROSE,
    XIANGLING,
    ZHONGLI,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.frostbearer.models import FrostbearerInputs
from gi_simulator.equipment.weapons.fruit_of_fulfillment.mechanics import expire_fruit_of_fulfillment
from gi_simulator.equipment.weapons.wandering_evenstar.mechanics import (
    expire_wandering_evenstar,
    refresh_wandering_evenstar,
)
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.barbara.definition import DEFINITION as BARBARA_DEF
from gi_simulator.skills.sucrose.definition import DEFINITION as SUCROSE_DEF


def _member(identity, weapon_key=None, refinement=1, *, always_proc=False, buffs=()):
    weapon = load_weapon(weapon_key, refinement=refinement) if weapon_key else None
    if weapon is not None and always_proc:
        weapon = weapon.model_copy(update={'always_proc': True})
    return PartyMember(character=load_character(identity.key), weapon=weapon, buffs=list(buffs))


def _battle_member(identity, weapon_key, refinement=1, *, always_proc=False):
    return PartyMember(
        character=load_character(identity.key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement, always_proc=always_proc),
    )


def _damage_logs(res, *, actor=None, skill_contains=None):
    logs = [e for e in res.logs if e.kind == 'damage']
    if actor is not None:
        logs = [e for e in logs if e.actor == actor]
    if skill_contains is not None:
        logs = [e for e in logs if skill_contains in e.details.get('skill', '')]
    return logs


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('frostbearer', [60.0, 80.0, 200.0], [100.0, 140.0, 360.0]),
        ('hakushinring', [10.0], [20.0]),
        ('fruitoffulfillment', [24.0], [36.0]),
        ('wanderingevenstar', [24.0], [48.0]),
        ('flowingpurity', [8.0, 2.0, 12.0], [16.0, 4.0, 24.0]),
    ],
)
def test_refinement_parameters_and_mechanisms(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    mechanisms = resolve(reg.mechanisms_loader)
    record, *_ = read_weapon_data(key)
    ranks = [validator(record[f'r{r}'], r) for r in range(1, 6)]
    assert ranks[0] == pytest.approx(r1_expected)
    assert ranks[4] == pytest.approx(r5_expected)
    summary = summary_builder(ranks[0])
    assert isinstance(summary, dict) and summary
    for item in mechanisms:
        assert callable(resolve(item['implementation']))


# ---------------------------------------------------------------------------
# 1. 忍冬之果 frostbearer
# ---------------------------------------------------------------------------


def test_frostbearer_r1_and_r5_multiplier_with_cryo_aura():
    for refinement, base_mult, cryo_mult in ((1, 80.0, 200.0), (5, 140.0, 360.0)):
        req = ActionRequest(
            party=[_member(MONA, 'frostbearer', refinement=refinement, always_proc=True)],
            active_index=0,
            action=Skill(name='普通攻击', damage_type='normal', multiplier=100.0, element=Element.HYDRO),
            hit_contexts=[
                HitContext(
                    hit=True,
                    enemy_auras_after=[],
                    equipment_inputs={MONA.character_id: {'weapon:frostbearer': FrostbearerInputs(ready=True, proc=True)}},
                )
            ],
        )
        res_plain = calculate_action(req)
        assert len(res_plain.state_events) == 1
        assert res_plain.state_events[0].amount == pytest.approx(base_mult)

        req_cryo = req.model_copy(
            update={
                'hit_contexts': [
                    HitContext(
                        hit=True,
                        enemy_auras_after=['cryo'],
                        equipment_inputs={MONA.character_id: {'weapon:frostbearer': FrostbearerInputs(ready=True, proc=True)}},
                    )
                ]
            }
        )
        res_cryo = calculate_action(req_cryo)
        assert len(res_cryo.state_events) == 1
        assert res_cryo.state_events[0].amount == pytest.approx(cryo_mult)


def test_frostbearer_conditions_off_field_skill_miss_and_prob_fail():
    base_party = [_member(MONA, 'frostbearer', refinement=1), _member(SUCROSE, 'wanderingevenstar', refinement=1)]
    # 后台不触发
    res_off = calculate_action(ActionRequest(
        party=base_party,
        caster_index=0,
        active_index=1,
        action=Skill(name='普通攻击', damage_type='normal', multiplier=100.0, element=Element.HYDRO),
        hit_contexts=[HitContext(hit=True)],
    ))
    assert res_off.state_events == []

    # 战技不触发
    res_skill = calculate_action(ActionRequest(
        party=base_party,
        active_index=0,
        action=Skill(name='元素战技', damage_type='skill', multiplier=100.0, element=Element.HYDRO),
        hit_contexts=[HitContext(hit=True)],
    ))
    assert res_skill.state_events == []

    # 未命中不触发
    res_miss = calculate_action(ActionRequest(
        party=base_party,
        active_index=0,
        action=Skill(name='普通攻击', damage_type='normal', multiplier=100.0, element=Element.HYDRO),
        hit_contexts=[HitContext(hit=False)],
    ))
    assert res_miss.state_events == []

    # 概率失败不触发、不进冷却
    res_fail = calculate_action(ActionRequest(
        party=base_party,
        active_index=0,
        action=Skill(name='普通攻击', damage_type='normal', multiplier=100.0, element=Element.HYDRO),
        hit_contexts=[
            HitContext(
                hit=True,
                equipment_inputs={MONA.character_id: {'weapon:frostbearer': FrostbearerInputs(ready=True, proc=False)}},
            )
        ],
    ))
    assert res_fail.state_events == []


def test_frostbearer_cooldown_boundary_and_one_frame_delay():
    # 先确定一次普通攻击命中帧与释放帧
    probe = simulate_battle(BattleRequest(
        party=[_battle_member(MONA, 'frostbearer', refinement=5)],
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=20)])],
    ))
    assert probe.completed, probe.error
    first_hit = _damage_logs(probe, actor=MONA.character_id, skill_contains='因果点破')[0].frame
    release_frame = probe.duration_frames - 20
    proc_logs = _damage_logs(probe, actor=MONA.character_id, skill_contains='忍冬之果')
    assert len(proc_logs) == 1
    assert proc_logs[0].frame == first_hit + 1

    # 第二次普攻将在 release_frame + wait + first_hit 帧命中；
    # 令 release_frame + wait + first_hit == first_hit + 600 -> wait = 600 - release_frame
    wait_600 = 600 - release_frame
    at_600 = simulate_battle(BattleRequest(
        party=[_battle_member(MONA, 'frostbearer', refinement=5)],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=wait_600),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=20),
        ])],
    ))
    assert len(_damage_logs(at_600, actor=MONA.character_id, skill_contains='忍冬之果')) == 1

    at_601 = simulate_battle(BattleRequest(
        party=[_battle_member(MONA, 'frostbearer', refinement=5)],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=wait_600 + 1),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=20),
        ])],
    ))
    assert len(_damage_logs(at_601, actor=MONA.character_id, skill_contains='忍冬之果')) == 2


# ---------------------------------------------------------------------------
# 2. 白辰之环 hakushinring
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('reaction', 'elements', 'expected_other'),
    [
        (Reaction.AGGRAVATE, [Element.ELECTRO, Element.DENDRO], Element.DENDRO),
        (Reaction.QUICKEN, [Element.ELECTRO, Element.DENDRO], Element.DENDRO),
        (Reaction.HYPERBLOOM, [Element.DENDRO, Element.HYDRO, Element.ELECTRO], Element.DENDRO),
        (Reaction.OVERLOADED, [Element.PYRO, Element.ELECTRO], Element.PYRO),
        (Reaction.ELECTRO_CHARGED, [Element.ELECTRO, Element.HYDRO], Element.HYDRO),
        (Reaction.LUNAR_CHARGED, [Element.ELECTRO, Element.HYDRO], Element.HYDRO),
        (Reaction.SUPERCONDUCT, [Element.ELECTRO, Element.CRYO], Element.CRYO),
        (Reaction.STELLAR_CONDUCT, [Element.ELECTRO, Element.CRYO], Element.CRYO),
        (Reaction.SWIRL, [Element.ANEMO, Element.ELECTRO], Element.ANEMO),
        (Reaction.CRYSTALLIZE, [Element.ELECTRO, Element.GEO], Element.GEO),
    ],
)
def test_hakushinring_reactions_and_refinements(reaction, elements, expected_other):
    other_char = {
        Element.DENDRO: NAHIDA,
        Element.PYRO: XIANGLING,
        Element.HYDRO: MONA,
        Element.CRYO: SUCROSE,
        Element.ANEMO: SUCROSE,
        Element.GEO: ZHONGLI,
    }[expected_other]
    if expected_other == Element.CRYO:
        other_party = [_member(LISA, 'hakushinring', refinement=5), _member(FISCHL, 'thestringless', refinement=5)]
        expected_targets = {0, 1}
    else:
        other_party = [
            _member(LISA, 'hakushinring', refinement=5),
            _member(FISCHL, 'thestringless', refinement=5),
            _member(other_char),
            _member(BENNETT if expected_other != Element.PYRO else MONA),
        ]
        expected_targets = {0, 1, 2}

    req = ActionRequest(
        party=other_party,
        active_index=0,
        action=Skill(name='dummy', multiplier=0.0, element=Element.NONE),
    )
    res = record_combat_events(req, [ReactionEvent(source_id=LISA.character_id, reaction=reaction, elements=elements)])
    assert {e.target_index for e in res.applied_effects} == expected_targets
    for eff in res.applied_effects:
        assert eff.duration == 6
        target_ele = other_party[eff.target_index].character.element
        assert eff.buff.elemental_damage_bonus[target_ele] == pytest.approx(0.20)


def test_hakushinring_non_trigger_and_icd_boundary():
    party = [
        _member(LISA, 'hakushinring', refinement=1),
        _member(NAHIDA, 'fruitoffulfillment', refinement=1),
        _member(FISCHL, 'thestringless', refinement=5),
    ]
    # 后台不触发
    req_off = ActionRequest(
        party=party,
        active_index=1,
        action=Skill(name='dummy', multiplier=0.0, element=Element.NONE),
    )
    res_off = record_combat_events(
        req_off,
        [ReactionEvent(source_id=LISA.character_id, reaction=Reaction.AGGRAVATE, elements=[Element.ELECTRO, Element.DENDRO])],
    )
    assert res_off.applied_effects == []

    # 蔓激化、火扩散、燃烧 ongoing 不触发
    req_on = req_off.model_copy(update={'active_index': 0})
    for bad_ev in (
        ReactionEvent(source_id=LISA.character_id, reaction=Reaction.SPREAD, elements=[Element.DENDRO, Element.ELECTRO]),
        ReactionEvent(source_id=LISA.character_id, reaction=Reaction.SWIRL, elements=[Element.ANEMO, Element.PYRO]),
        ReactionEvent(source_id=LISA.character_id, reaction=Reaction.BURNING, elements=[Element.PYRO, Element.DENDRO], ongoing=True),
    ):
        assert record_combat_events(req_on, [bad_ev]).applied_effects == []

    # 同一次触发中两名雷角色（丽莎、菲谢尔）都能获得 +10% 雷伤，随后雷元素进入 60 帧内置冷却
    res_r1 = record_combat_events(
        req_on,
        [ReactionEvent(source_id=LISA.character_id, reaction=Reaction.AGGRAVATE, elements=[Element.ELECTRO, Element.DENDRO])],
    )
    assert {e.target_index for e in res_r1.applied_effects} == {0, 1, 2}
    assert res_r1.applied_effects[0].buff.elemental_damage_bonus[Element.ELECTRO] == pytest.approx(0.10)

    # 按帧战斗验证 1 秒内置冷却（60 帧到期，61 帧就绪）
    res_battle = simulate_battle(BattleRequest(
        party=[_battle_member(NAHIDA, 'fruitoffulfillment', refinement=1), _battle_member(LISA, 'hakushinring', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor='nahida', action='skill'),
            Swap(actor='lisa'),
            ActionCommand(actor='lisa', action='normal_attack_1'),
            Wait(frames=80),
        ])],
    ))
    assert res_battle.completed, res_battle.error
    icd_exp = [e for e in res_battle.logs if e.kind == 'state_expire' and e.details.get('key') == 'hakushinring.icd.electro']
    assert len(icd_exp) == 1
    first_proc = [e for e in res_battle.logs if e.kind == 'damage' and e.actor == LISA.character_id][0].frame
    assert icd_exp[0].frame == first_proc + 61


# ---------------------------------------------------------------------------
# 3. 盈满之实 fruitoffulfillment
# ---------------------------------------------------------------------------


def test_fruitoffulfillment_stacks_r1_r5_off_field_and_non_extra():
    for refinement, em_per_stack in ((1, 24.0), (5, 36.0)):
        req = ActionRequest(
            party=[_member(NAHIDA, 'fruitoffulfillment', refinement=refinement), _member(LISA, 'hakushinring', refinement=1)],
            active_index=1,  # 纳西妲在后台
            action=Skill(name='dummy', multiplier=0.0, element=Element.NONE),
        )
        base_stats = resolve_member_stats(req, 0, non_extra=True)
        for _ in range(6):  # 叠 6 次验证上限 5 层
            res = record_combat_events(
                req,
                [ReactionEvent(source_id=NAHIDA.character_id, reaction=Reaction.HYPERBLOOM, elements=[Element.DENDRO, Element.HYDRO, Element.ELECTRO])],
            )
            req = apply_action_result(req, res)
            req = expire_fruit_of_fulfillment(req, NAHIDA.character_id, key='fruitoffulfillment.icd')

        stats_5 = resolve_member_stats(req, 0, non_extra=True)
        assert stats_5['elemental_mastery'] == pytest.approx(base_stats['elemental_mastery'] + em_per_stack * 5)
        char_base_atk = req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        weapon_base_atk = resolve_weapon_properties(req.party[0].weapon)[1]
        base_atk = char_base_atk + weapon_base_atk
        assert stats_5['attack'] == pytest.approx(base_stats['attack'] - base_atk * 0.25)

    # 燃烧 ongoing=True 与他人触发不计入
    req_ignore = ActionRequest(
        party=[_member(NAHIDA, 'fruitoffulfillment', refinement=1), _member(LISA, 'hakushinring', refinement=1)],
        active_index=0,
        action=Skill(name='dummy', multiplier=0.0, element=Element.NONE),
    )
    res_ignore = record_combat_events(
        req_ignore,
        [
            ReactionEvent(source_id=NAHIDA.character_id, reaction=Reaction.BURNING, elements=[Element.PYRO, Element.DENDRO], ongoing=True),
            ReactionEvent(source_id=LISA.character_id, reaction=Reaction.AGGRAVATE, elements=[Element.ELECTRO, Element.DENDRO]),
        ],
    )
    assert apply_action_result(req_ignore, res_ignore).equipment_states == {}


def test_fruitoffulfillment_icd_and_stack_loss_boundaries():
    # 按帧战斗：纳西妲挂草后，菲谢尔/丽莎在后台与前台触发反应，验证 18 帧间隔和 360 帧逐层消退
    res = simulate_battle(BattleRequest(
        party=[_battle_member(NAHIDA, 'fruitoffulfillment', refinement=1), _battle_member(LISA, 'hakushinring', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor='nahida', action='skill'),
            Swap(actor='lisa'),
            ActionCommand(actor='lisa', action='normal_attack_1'),
            Wait(frames=800),
        ])],
    ))
    assert res.completed, res.error
    icd_exps = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'fruitoffulfillment.icd']
    loss_exps = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'fruitoffulfillment.stack_loss']
    assert icd_exps
    assert loss_exps
    # 0.3 秒间隔：icd 到期帧为触发帧 + 19
    assert icd_exps[0].frame == loss_exps[0].frame - 360 + 19
    # 360 帧失去 1 层（到 0 层）
    assert loss_exps[0].details['stacks'] == 0


# ---------------------------------------------------------------------------
# 4. 流浪的晚星 wanderingevenstar
# ---------------------------------------------------------------------------


def test_wanderingevenstar_r1_r5_non_extra_em_and_stacking():
    for refinement, ratio in ((1, 0.24), (5, 0.48)):
        party = [
            _member(
                SUCROSE,
                'wanderingevenstar',
                refinement=refinement,
                buffs=[Buff(name='额外精通测试', elemental_mastery=200.0, extra=True)],
            ),
            _member(BARBARA, 'flowingpurity', refinement=1),
        ]
        req = ActionRequest(
            party=party,
            active_index=1,  # 砂糖在后台
            action=Skill(name='dummy', multiplier=0.0, element=Element.NONE),
        )
        non_extra_em = resolve_member_stats(req, 0, non_extra=True)['elemental_mastery']
        base_sucrose_atk = resolve_member_stats(req, 0)['attack']
        base_barbara_atk = resolve_member_stats(req, 1)['attack']

        refreshed = refresh_wandering_evenstar(req, SUCROSE.character_id)
        expected_self = non_extra_em * ratio
        expected_party = expected_self * 0.3
        assert resolve_member_stats(refreshed, 0)['attack'] == pytest.approx(base_sucrose_atk + expected_self)
        assert resolve_member_stats(refreshed, 1)['attack'] == pytest.approx(base_barbara_atk + expected_party)

        expired = expire_wandering_evenstar(refreshed, SUCROSE.character_id)
        assert resolve_member_stats(expired, 0)['attack'] == pytest.approx(base_sucrose_atk)
        assert resolve_member_stats(expired, 1)['attack'] == pytest.approx(base_barbara_atk)

    # 两把同名武器可叠加
    two_party = [
        _member(SUCROSE, 'wanderingevenstar', refinement=1),
        _member(MONA, 'wanderingevenstar', refinement=1),
        _member(BARBARA, 'flowingpurity', refinement=1),
    ]
    req2 = ActionRequest(party=two_party, active_index=2, action=Skill(name='dummy', multiplier=0.0, element=Element.NONE))
    em_s = resolve_member_stats(req2, 0, non_extra=True)['elemental_mastery']
    em_m = resolve_member_stats(req2, 1, non_extra=True)['elemental_mastery']
    base_b = resolve_member_stats(req2, 2)['attack']
    req2 = refresh_wandering_evenstar(req2, SUCROSE.character_id)
    req2 = refresh_wandering_evenstar(req2, MONA.character_id)
    assert resolve_member_stats(req2, 2)['attack'] == pytest.approx(base_b + (em_s + em_m) * 0.24 * 0.3)


def test_wanderingevenstar_battle_periodic_refresh_and_snapshot():
    res = simulate_battle(BattleRequest(
        party=[_battle_member(SUCROSE, 'wanderingevenstar', refinement=1), _battle_member(BARBARA, 'flowingpurity', refinement=1)],
        rotations=[Rotation(steps=[Wait(frames=650)])],
    ))
    assert res.completed, res.error
    refreshes = [e for e in res.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'wanderingevenstar.refresh']
    assert [e.frame for e in refreshes] == [0, 600]


# ---------------------------------------------------------------------------
# 5. 纯水流华 flowingpurity
# ---------------------------------------------------------------------------


def _skill_cast_action():
    return SUCROSE_DEF.action('skill')


def test_flowingpurity_r1_r5_skill_bond_and_clear():
    for refinement, skill_bonus, per_1000, cap in ((1, 8.0, 2.0, 12.0), (5, 16.0, 4.0, 24.0)):
        # 给砂糖 +40000 生命值上限，使 24% 生命之契 > 芭芭拉单次爆发治疗量，先部分清除再完全清零
        party = [
            _member(SUCROSE, 'flowingpurity', refinement=refinement, buffs=[Buff(name='生命值', flat_hp=40000.0)]),
            _member(BARBARA, 'wanderingevenstar', refinement=1),
        ]
        max_hp = 50000.0
        health_states = {
            SUCROSE.character_id: HealthState(current=max_hp, maximum=max_hp, bond=0.0),
            BARBARA.character_id: HealthState(current=15000.0, maximum=15000.0, bond=0.0),
        }
        req = ActionRequest(
            party=party,
            active_index=0,
            action=_skill_cast_action(),
            health_states=health_states,
        )
        res_skill = calculate_action(req)
        skill_effs = [e for e in res_skill.applied_effects if e.effect_id == 'flowingpurity.skill_eledmg']
        assert len(skill_effs) == 1
        assert skill_effs[0].buff.all_elemental_damage_bonus == pytest.approx(skill_bonus / 100)
        actual_max_hp = res_skill.health_states[SUCROSE.character_id].maximum
        expected_bond = actual_max_hp * 0.24
        assert res_skill.health_states[SUCROSE.character_id].bond == pytest.approx(expected_bond)

        req_after_skill = apply_action_result(req, res_skill)
        # 芭芭拉爆发治疗（部分清除，未清零）：不触发第二段加成
        res_partial_heal = calculate_action(req_after_skill.model_copy(update={
            'caster_index': 1,
            'active_index': 0,
            'action': BARBARA_DEF.action('burst'),
            'ignore_burst_energy': True,
        }))
        assert [e for e in res_partial_heal.applied_effects if e.effect_id == 'flowingpurity.bond_eledmg'] == []
        partial_heal = sum(e.theoretical for e in res_partial_heal.health_events
                           if e.target_id == SUCROSE.character_id and e.reason == 'healing')
        assert res_partial_heal.health_states[SUCROSE.character_id].bond == pytest.approx(expected_bond - partial_heal)
        assert partial_heal < expected_bond
        req_after_partial = apply_action_result(req_after_skill, res_partial_heal)

        # 再次治疗彻底清除到 0：累计清除 expected_bond 点
        res_clear = calculate_action(req_after_partial.model_copy(update={
            'caster_index': 1,
            'active_index': 0,
            'action': BARBARA_DEF.action('burst'),
            'ignore_burst_energy': True,
        }))
        assert res_clear.health_states[SUCROSE.character_id].bond == 0
        expected_clear_bonus = min(cap, expected_bond / 1000.0 * per_1000) / 100.0
        clear_effs = [e for e in res_clear.applied_effects if e.effect_id == 'flowingpurity.bond_eledmg']
        assert len(clear_effs) == 1
        assert clear_effs[0].buff.all_elemental_damage_bonus == pytest.approx(expected_clear_bonus)


def test_flowingpurity_off_field_and_icd_boundary():
    # 后台施放战技不触发
    req_off = ActionRequest(
        party=[_member(SUCROSE, 'flowingpurity', refinement=1), _member(BARBARA, 'wanderingevenstar', refinement=1)],
        caster_index=0,
        active_index=1,
        action=_skill_cast_action(),
    )
    assert [e for e in calculate_action(req_off).applied_effects if e.effect_id.startswith('flowingpurity.')] == []

    # 按帧战斗验证 10 秒（600 帧）冷却边界：第 600 帧仍在冷却，第 601 帧就绪
    res = simulate_battle(BattleRequest(
        party=[_battle_member(BARBARA, 'flowingpurity', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=620),
        ])],
    ))
    assert res.completed, res.error
    icd_exp = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'flowingpurity.icd']
    assert len(icd_exp) == 1
    assert icd_exp[0].frame == 601
