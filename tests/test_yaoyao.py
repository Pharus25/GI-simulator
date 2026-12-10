"""瑶瑶（yaoyao）机制与按帧战斗验收测试。"""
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
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.yaoyao.actions import (
    burst_initial,
    burst_radish,
    c6_mega_radish,
    cast_adeptal_radish,
    cast_burst,
    cast_mega_radish,
    cast_skill,
    cast_skill_radish,
    charged_attack,
    normal_attack_1,
    skill_radish,
)
from gi_simulator.skills.yaoyao.definition import CHARACTER_ID, DEFINITION
from gi_simulator.models.health import HealthState
from gi_simulator.skills.yaoyao.models import YaoyaoInputs, YaoyaoState


def _member(cons: int = 0, asc: int = 6, weapon_key: str | None = None) -> PartyMember:
    weapon = None if weapon_key is None else load_weapon(weapon_key)
    return PartyMember(character=load_character('yaoyao', level=90, ascension=asc), constellation=cons, weapon=weapon)


def test_registration_and_upstream_data():
    registration = character_registration('yaoyao')
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers():
    yaoyao = _member()

    def dmg(skill):
        return calculate_damage(SimulationRequest(character=yaoyao.character, skill=skill))

    na1 = dmg(normal_attack_1(level=10))
    assert na1.breakdown.skill_multiplier == pytest.approx(1.008168, rel=1e-4)

    ca = dmg(charged_attack(level=10))
    assert ca.breakdown.skill_multiplier == pytest.approx(2.227, rel=1e-4)

    sr = dmg(skill_radish(level=10))
    assert sr.breakdown.skill_multiplier == pytest.approx(0.53856, rel=1e-4)

    bi = dmg(burst_initial(level=10))
    assert bi.breakdown.skill_multiplier == pytest.approx(2.06208, rel=1e-4)

    br = dmg(burst_radish(level=10))
    assert br.breakdown.skill_multiplier == pytest.approx(1.29888, rel=1e-4)

    mega = dmg(c6_mega_radish())
    assert mega.breakdown.skill_multiplier == pytest.approx(0.75)
    assert c6_mega_radish().damage_type is None


def test_constellation_skill_levels():
    c2 = _member(cons=2)
    c3 = _member(cons=3)
    c5 = _member(cons=5)

    assert DEFINITION.talent_level('combat2', 10, c2.constellation, 'base') == 10
    assert DEFINITION.talent_level('combat2', 10, c3.constellation, 'base') == 13
    assert DEFINITION.talent_level('combat3', 10, c3.constellation, 'base') == 10
    assert DEFINITION.talent_level('combat3', 10, c5.constellation, 'base') == 13


def test_c1_c2_c4_a4_and_c6_explicit_actions():
    nahida = PartyMember(character=load_character('nahida', level=90, ascension=6))

    # C4: 施放战技或爆发按生命值上限 0.3% 提升精通（Extra，上限 120）
    yaoyao_c4 = _member(cons=4)
    req = ActionRequest(party=[yaoyao_c4, nahida], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    assert len(res_e.applied_effects) == 1
    c4_eff = res_e.applied_effects[0]
    assert c4_eff.buff.extra is True
    expected_em = min(120.0, resolve_member_stats(req, 0)['hp'] * 0.003)
    assert c4_eff.buff.elemental_mastery == pytest.approx(expected_em)

    # C1 / A4 / C2: 桂子仙机期间投掷白玉萝卜
    yaoyao_c6 = _member(cons=6, asc=6)
    req_q = ActionRequest(party=[yaoyao_c6, nahida], caster_index=0, active_index=0, action=cast_burst())
    res_q = calculate_action(req_q)
    req_after_q = apply_action_result(req_q, res_q)
    assert req_after_q.character_states[CHARACTER_ID].adeptal_legacy_active is True

    # 切到纳西妲前台后，白玉萝卜命中应给予纳西妲 C1 +15% 草伤，并给瑶瑶 C2 回 3 点能量
    radish_req = req_after_q.model_copy(
        update={
            'active_index': 1,
            'action': cast_skill_radish(),
            'character_inputs': {CHARACTER_ID: YaoyaoInputs(c2_ready=True)},
        }
    )
    res_r = calculate_action(radish_req)
    assert res_r.damages[0].breakdown.skill_multiplier == pytest.approx(1.5334, rel=1e-4)
    assert len(res_r.healings) == 2
    assert res_r.healings[0].healing.multiplier == pytest.approx(0.042857, rel=1e-4)
    assert any(e.effect_id == 'yaoyao.c1' and e.target_index == 1 and e.buff.elemental_damage_bonus for e in res_r.applied_effects)
    assert any(ev.amount == pytest.approx(3.0) for ev in res_r.energy_events)
    assert any(p.effect_id == 'yaoyao.a4_heal' and p.duration == pytest.approx(5.0) for p in res_r.periodic_effects)

    # C6 大萝卜不触发 C1 与 A4
    mega_req = req_after_q.model_copy(update={'active_index': 1, 'action': cast_mega_radish()})
    res_mega = calculate_action(mega_req)
    assert res_mega.damages[0].breakdown.skill_multiplier == pytest.approx(0.75)
    assert len(res_mega.applied_effects) == 0
    assert len(res_mega.periodic_effects) == 0
    assert len(res_mega.energy_events) == 0
    assert res_mega.healings[0].healing.multiplier == pytest.approx(0.075)


def test_battle_skill_timings_particles_and_c6_mega_radish():
    yaoyao = _member(cons=6, asc=6)
    res = simulate_battle(
        BattleRequest(
            party=[yaoyao],
            damage_mode='expected',
            equipment_states={'yaoyao': {'energy': 0}},
            rotations=[Rotation(steps=[ActionCommand(actor='yaoyao', action='skill'), Wait(frames=660)])],
        )
    )
    assert res.error is None
    dmg_logs = [log for log in res.logs if log.kind == 'damage']
    skill_hits = [log for log in dmg_logs if log.details.get('action') == 'skill_radish']
    mega_hits = [log for log in dmg_logs if log.details.get('action') == 'mega_radish']
    # 月桂于第 63 帧出场，第 92 帧起每 60 帧投掷，13 帧后命中：105..645 共 10 次
    assert [log.frame for log in skill_hits] == [105 + 60 * i for i in range(10)]
    # 第 3 次（212 帧）与第 6 次（392 帧）投掷额外大萝卜，20 帧后命中：232、412
    assert [log.frame for log in mega_hits] == [232, 412]
    # 1.5s 产球冷却：10 次投掷（间隔 60 帧），每两次最多产 1 球 -> 第 1/3/5/7/9 次共 5 球（前台同色 15.0 能量）
    assert res.final_state['equipment'][str(CHARACTER_ID)]['energy'] == pytest.approx(15.0)


def _burst_dash_swap(health=None):
    yaoyao = _member(cons=2, asc=6)
    nahida = PartyMember(character=load_character('nahida', level=90, ascension=6))
    return simulate_battle(
        BattleRequest(
            party=[yaoyao, nahida],
            damage_mode='expected',
            equipment_states={'yaoyao': {'energy': 80}},
            health_states=health or {},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='yaoyao', action='burst'),
                        ActionCommand(actor='yaoyao', action='dash'),
                        ActionCommand(actor='yaoyao', action='jump'),
                        Wait(frames=200),
                        Swap(actor='nahida'),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )


def test_battle_burst_a1_a4_and_exit_field():
    # 场上角色生命值不高于 70% 时萝卜砸向角色（gcsim），治疗并触发突破四。
    res = _burst_dash_swap({'yaoyao': HealthState(current=1000, maximum=20000)})
    assert res.error is None
    dmg_logs = [log for log in res.logs if log.kind == 'damage']
    # 爆发初段第 16 帧命中
    assert dmg_logs[0].frame == 16
    # 退场后桂子仙机立刻结束，剩余状态已清理
    state = res.final_state['characters'][str(CHARACTER_ID)]
    assert state['adeptal_legacy_active'] is False
    assert state['jumping_count'] == 0
    # 退场后不再有新弹跳萝卜命中
    swap_frame = next(log.frame for log in res.logs if log.kind == 'swap')
    late_radishes = [
        log for log in dmg_logs
        if log.frame > swap_frame + 13 and log.details.get('action') in ('skill_radish', 'adeptal_radish')
    ]
    assert late_radishes == []
    # A4 治疗在退场后仍会跳满 5 秒
    a4_heals = [log for log in res.logs if log.kind == 'action_resolved' and log.details.get('action') == '推己及人']
    assert len(a4_heals) >= 2 and all(log.frame > swap_frame for log in a4_heals)
    # 突破一的萝卜总砸向敌人，不治疗（gcsim a1Throw）
    first_radish = next(log for log in res.logs if log.kind == 'action_resolved' and log.details.get('action') == 'adeptal_radish')
    assert not [log for log in res.logs if log.kind == 'healing' and log.frame == first_radish.frame]


def test_battle_full_hp_radishes_target_the_enemy():
    """gcsim 默认站位：生命值高于 70% 时萝卜砸向 2.4 米外的敌人，2 米炸裂范围覆盖不到角色，不治疗、不触发突破四。"""
    res = _burst_dash_swap()
    assert res.error is None
    radishes = [log for log in res.logs if log.kind == 'damage' and log.details.get('action') == 'adeptal_radish']
    assert radishes
    heals = [log for log in res.logs if log.kind == 'healing']
    assert heals == []
    a4_heals = [log for log in res.logs if log.kind == 'action_resolved' and log.details.get('action') == '推己及人']
    assert a4_heals == []
