"""character kaeya: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects, SkillAction
from gi_simulator.models.events import ShieldEvent
from gi_simulator.models.health import HealthChange
from gi_simulator.skills.kaeya import (
    CHARACTER_ID,
    cast_burst,
    cast_charged_attack,
    cast_skill,
)
from gi_simulator.skills.kaeya import hooks as kaeya_hooks
from gi_simulator.skills.kaeya.definition import DEFINITION
from gi_simulator.skills.kaeya.models import KaeyaState


def test_registration_and_upstream_data():
    registration = character_registration('kaeya')
    resolve(registration.validate_data)(None)


def test_single_hit_and_talent_upgrades():
    kaeya_c0 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=0)
    kaeya_c3 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=3)
    kaeya_c5 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=5)

    n1 = calculate_action(
        ActionRequest(
            party=[kaeya_c0],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='kaeya', character_id=CHARACTER_ID, key='normal_attack_1'),
        )
    )
    ca = calculate_action(
        ActionRequest(party=[kaeya_c0], caster_index=0, active_index=0, action=cast_charged_attack())
    )
    assert len(n1.damages) == 1
    assert len(ca.damages) == 2

    # 独立算式校验：90级凯亚无装备攻防抗暴期望
    stats = resolve_member_stats(ActionRequest(party=[kaeya_c0], action=cast_skill()), 0)
    atk = stats['attack']
    cr = stats['crit_rate']
    cd = stats['crit_damage']
    def_mult = (90 + 100) / ((90 + 100) + (110 + 100))
    res_mult = 1.0 - 0.10
    n1_mult = DEFINITION.parameter('combat1', 'param1', 10)
    expected_n1 = atk * n1_mult * def_mult * res_mult * (1 + cr * cd)
    assert n1.damages[0].expected == pytest.approx(expected_n1, rel=1e-6)

    # C3 提升战技 3 级，C5 提升爆发 3 级
    skill_c0 = calculate_action(
        ActionRequest(party=[kaeya_c0], caster_index=0, active_index=0, action=cast_skill(level=10))
    )
    skill_c3 = calculate_action(
        ActionRequest(party=[kaeya_c3], caster_index=0, active_index=0, action=cast_skill(level=10))
    )
    skill_mult_10 = DEFINITION.parameter('combat2', 'param1', 10)
    skill_mult_13 = DEFINITION.parameter('combat2', 'param1', 13)
    assert skill_c3.damages[0].expected / skill_c0.damages[0].expected == pytest.approx(
        skill_mult_13 / skill_mult_10, rel=1e-6
    )

    icicle_c0 = calculate_action(
        ActionRequest(
            party=[kaeya_c0],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='kaeya', character_id=CHARACTER_ID, key='icicle_tick', level=10),
        )
    )
    icicle_c5 = calculate_action(
        ActionRequest(
            party=[kaeya_c5],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='kaeya', character_id=CHARACTER_ID, key='icicle_tick', level=10),
        )
    )
    burst_mult_10 = DEFINITION.parameter('combat3', 'param1', 10)
    burst_mult_13 = DEFINITION.parameter('combat3', 'param1', 13)
    assert icicle_c5.damages[0].expected / icicle_c0.damages[0].expected == pytest.approx(
        burst_mult_13 / burst_mult_10, rel=1e-6
    )


def test_c1_cryo_aura_crit_rate():
    kaeya_c1 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=1)
    n1_action = SkillAction(character_key='kaeya', character_id=CHARACTER_ID, key='normal_attack_1')

    no_aura = calculate_action(
        ActionRequest(
            party=[kaeya_c1],
            caster_index=0,
            active_index=0,
            action=n1_action,
            hit_contexts=[HitContext(enemy_auras=[])],
        )
    )
    cryo_aura = calculate_action(
        ActionRequest(
            party=[kaeya_c1],
            caster_index=0,
            active_index=0,
            action=n1_action,
            hit_contexts=[HitContext(enemy_auras=['cryo'])],
        )
    )
    frozen_aura = calculate_action(
        ActionRequest(
            party=[kaeya_c1],
            caster_index=0,
            active_index=0,
            action=n1_action,
            hit_contexts=[HitContext(enemy_auras=['frozen'])],
        )
    )
    assert any(u.values.get('crit_rate') == pytest.approx(0.15) for u in cryo_aura.damages[0].buff_usages)
    assert any(u.values.get('crit_rate') == pytest.approx(0.15) for u in frozen_aura.damages[0].buff_usages)
    assert not any(u.values.get('crit_rate') == pytest.approx(0.15) for u in no_aura.damages[0].buff_usages)

    # C1 对战技无效
    skill_cryo = calculate_action(
        ActionRequest(
            party=[kaeya_c1],
            caster_index=0,
            active_index=0,
            action=cast_skill(),
            hit_contexts=[HitContext(enemy_auras=['cryo'])],
        )
    )
    assert not any(u.values.get('crit_rate') == pytest.approx(0.15) for u in skill_cryo.damages[0].buff_usages)


def test_a1_heal_and_c4_shield():
    kaeya_c4 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=4)

    # 突破一：战技命中恢复攻击力 15% 生命值
    res_skill = calculate_action(
        ActionRequest(party=[kaeya_c4], caster_index=0, active_index=0, action=cast_skill())
    )
    assert len(res_skill.healings) == 1
    assert res_skill.healings[0].healing.multiplier == pytest.approx(0.15)
    assert res_skill.healings[0].target_id == CHARACTER_ID

    # 四命：生命值跌破 20% 触发 30% 最大生命值冰元素护盾，且进入 60s 冷却
    max_hp = resolve_member_stats(ActionRequest(party=[kaeya_c4], action=cast_skill()), 0)['hp']
    req = ActionRequest(
        party=[kaeya_c4],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        character_states={CHARACTER_ID: KaeyaState()},
        health_states={CHARACTER_ID: HealthState(current=max_hp * 0.5, maximum=max_hp)},
    )
    effects = ActionEffects()
    health_events = settle_health(
        req,
        [HealthChange(target_id=CHARACTER_ID, source_id=CHARACTER_ID, reason='drain', amount=-max_hp * 0.35)],
        effects,
    )
    kaeya_hooks.on_health_events(req, health_events, effects)
    shields = [e for e in effects.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields) == 1
    assert shields[0].element == 'cryo'
    assert shields[0].protects == 'target'
    assert shields[0].target_id == CHARACTER_ID
    assert shields[0].absorption == pytest.approx(max_hp * 0.30)
    assert shields[0].duration == pytest.approx(20.0)
    assert req.character_states[CHARACTER_ID].c4_ready is False

    # JSON 往返
    restored = KaeyaState.model_validate_json(req.character_states[CHARACTER_ID].model_dump_json())
    assert restored.c4_ready is False


def test_battle_burst_ticks_a4_freeze_particles_and_c6():
    # C0 爆发：13 跳，第 53 帧起每 40 帧一跳
    res_c0 = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=0)],
            equipment_states={'kaeya': {'energy': 60}},
            rotations=[Rotation(steps=[ActionCommand(actor='kaeya', action=cast_burst()), Wait(frames=600)])],
        )
    )
    assert res_c0.error is None
    icicle_logs_c0 = [log for log in res_c0.logs if log.kind == 'damage' and '凛冽轮舞' in log.details.get('skill', '')]
    assert len(icicle_logs_c0) == 13
    assert [log.frame for log in icicle_logs_c0] == list(range(53, 534, 40))

    # C6 爆发：17 跳（每 30 帧）且第 52 帧返还 15 能量
    res_c6 = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=6)],
            equipment_states={'kaeya': {'energy': 60}},
            rotations=[Rotation(steps=[ActionCommand(actor='kaeya', action=cast_burst()), Wait(frames=600)])],
        )
    )
    assert res_c6.error is None
    icicle_logs_c6 = [log for log in res_c6.logs if log.kind == 'damage' and '凛冽轮舞' in log.details.get('skill', '')]
    assert len(icicle_logs_c6) == 17
    assert [log.frame for log in icicle_logs_c6] == list(range(53, 534, 30))
    eq_c6 = res_c6.final_state['equipment']
    kaeya_eq_c6 = eq_c6.get(CHARACTER_ID) or eq_c6[str(CHARACTER_ID)]
    assert kaeya_eq_c6['energy'] == pytest.approx(15.0)

    # 突破四：霜袭冻结敌人额外产 1 个冰微粒（同种子对比有无水附着）
    kaeya_a4 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=0)
    barbara = PartyMember(character=load_character('barbara', level=90, ascension=6), constellation=0)
    battle_no_freeze = simulate_battle(
        BattleRequest(
            seed=7,
            damage_mode='expected',
            party=[kaeya_a4, barbara],
            equipment_states={'kaeya': {'energy': 0}, 'barbara': {'energy': 0}},
            rotations=[Rotation(steps=[ActionCommand(actor='kaeya', action=cast_skill()), Wait(frames=200)])],
        )
    )
    battle_freeze = simulate_battle(
        BattleRequest(
            seed=7,
            damage_mode='expected',
            party=[kaeya_a4, barbara],
            active_index=1,
            equipment_states={'kaeya': {'energy': 0}, 'barbara': {'energy': 0}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='barbara', action='normal_attack_1'),
                        Swap(actor='kaeya'),
                        ActionCommand(actor='kaeya', action=cast_skill()),
                        Wait(frames=200),
                    ]
                )
            ],
        )
    )
    assert battle_no_freeze.error is None
    assert battle_freeze.error is None
    e_no = (battle_no_freeze.final_state['equipment'].get(CHARACTER_ID) or battle_no_freeze.final_state['equipment'][str(CHARACTER_ID)])['energy']
    e_fr = (battle_freeze.final_state['equipment'].get(CHARACTER_ID) or battle_freeze.final_state['equipment'][str(CHARACTER_ID)])['energy']
    # 同元素微粒前台基础 3.0 能量，乘以凯亚 90 级充能效率
    er = resolve_member_stats(ActionRequest(party=[kaeya_a4], action=cast_skill()), 0)['energy_recharge']
    assert e_fr - e_no == pytest.approx(3.0 * er)


def test_battle_c1_reads_the_aura_left_by_earlier_hits():
    # 命中前钩子读取反应前的附着：霜袭挂冰的这一段没有加成，随后的普攻有。
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kaeya'), constellation=1)], log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'),
                                   Wait(frames=30)])]))
    assert out.completed, out.error
    names = [[u['name'] for u in e.details['buff_usages']] for e in out.logs if e.kind == 'damage']
    assert names == [[], ['卓越的血脉']]
