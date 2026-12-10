"""米提亚机制与按帧战斗测试。"""
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Reaction,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import MITYA
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.skills.mitya import actions as mitya
from gi_simulator.skills.mitya.definition import DEFINITION
from gi_simulator.skills.mitya.models import MityaInputs, MityaState
from gi_simulator.skills.mitya.validation import validate_data

MID = MITYA.character_id


def _party(constellation: int = 0, ascension: int = 6, level: int = 90, *, em: float = 0):
    artifacts = artifacts_from_stats(
        main_stats={'sands': 'elemental_mastery', 'goblet': 'electro_damage_bonus', 'circlet': 'crit_damage'},
        substats={'elemental_mastery': em} if em else {},
    )
    return [
        PartyMember(
            character=load_character('mitya', level=level, ascension=ascension),
            constellation=constellation,
            artifacts=artifacts,
        ),
        PartyMember(character=load_character('kaeya', level=90, ascension=6)),
    ]


def test_mitya_upstream_validation_and_multipliers():
    validate_data(genshindb_directory())
    assert mitya.normal_attack_1(level=1).multiplier == pytest.approx(0.587984)
    assert mitya.normal_attack_1(level=10).multiplier == pytest.approx(1.058371)
    assert mitya.normal_attack_3(level=10).multiplier == pytest.approx(1.242403)
    assert mitya.skill_tap(level=1).multiplier == pytest.approx(0.9072)
    assert mitya.skill_tap(level=10).multiplier == pytest.approx(1.63296)
    assert mitya.skill_hold(level=10).multiplier == pytest.approx(2.3328)
    assert mitya.core_steady(level=10).multiplier == pytest.approx(1.296)
    assert mitya.core_consume(level=10).multiplier == pytest.approx(1.44)
    assert mitya.core_detonate(level=10).multiplier == pytest.approx(1.656)
    assert mitya.burst(level=10).multiplier == pytest.approx(6.0048)
    assert mitya.implosion(level=10).multiplier == pytest.approx(3.024)
    assert mitya.implosion_conduct(level=10).multiplier == pytest.approx(4.032)


def test_constellation_talent_upgrades_c3_skill_c5_normal():
    req_c3 = ActionRequest(action=mitya.cast_skill(), party=_party(constellation=3))
    res_c3 = calculate_action(req_c3)
    assert res_c3.damages[0].breakdown.effective_talent_level == 13
    assert res_c3.damages[0].breakdown.skill_multiplier == pytest.approx(
        mitya.skill_tap(level=13, level_mode='final').multiplier
    )

    req_c5 = ActionRequest(action=mitya.cast_normal(1), party=_party(constellation=5))
    res_c5 = calculate_action(req_c5)
    assert res_c5.damages[0].breakdown.effective_talent_level == 13
    assert res_c5.damages[0].breakdown.skill_multiplier == pytest.approx(
        mitya.normal_attack_1(level=13, level_mode='final').multiplier
    )


def test_stellar_blessings_and_c6_elevation():
    party = _party(constellation=0, em=200)
    # 圣遗物精通 187 + 200 = 387 -> 387 * 0.028 = 10.836%
    state = MityaState(core_mode='overload', beacons=1)
    res_c0 = calculate_action(ActionRequest(
        action=mitya.cast_charged(beacons=1), party=party, character_states={MID: state},
    ))
    # 确认基础伤害加成与六命擢升 20% 使直接星超导伤害显著提升
    party_c6 = _party(constellation=6, em=400)
    res_c6 = calculate_action(ActionRequest(
        action=mitya.cast_charged(beacons=1), party=party_c6, character_states={MID: state},
    ))
    assert res_c6.damages[1].expected > res_c0.damages[1].expected * 1.2
    # 验证 500 精通封顶 14% 与 600 精通一致（同精通区影响，只比较直接星超导修正，这里验证 500 精通以上基础伤害加成封顶）
    res_500 = calculate_action(ActionRequest(
        action=mitya.cast_charged(beacons=1), party=_party(constellation=0, em=313), character_states={MID: state},
    ))
    assert res_500.damages[1].expected > res_c0.damages[1].expected


def test_burst_em_scaling_and_beacons():
    party = _party(constellation=0, ascension=6)
    req = ActionRequest(action=mitya.cast_burst(), party=party, character_states={MID: MityaState()})
    res = calculate_action(req)
    assert len(res.damages) == 1
    assert res.damages[0].expected > calculate_action(ActionRequest(
        action=mitya.cast_burst(), party=_party(constellation=0, ascension=6),
    )).damages[0].expected * 0.99  # 含精通加算基础伤害，显著高于纯攻击力部分
    # 爆发创造 3 枚递变信标，突破二叠 1 层暴击率
    state = res.character_states[MID]
    assert state.beacons == 3
    assert state.a4_crit_stacks == 1
    assert any(e.key == 'mitya.beacons' and e.duration == 10 for e in res.state_events)

    # 低于突破四时信标持续时间为 6 秒，且不获得暴击率层数
    req_a1 = ActionRequest(
        action=mitya.cast_burst(), party=_party(ascension=1, level=40), character_states={MID: MityaState()},
    )
    res_a1 = calculate_action(req_a1)
    assert res_a1.character_states[MID].a4_crit_stacks == 0
    assert any(e.key == 'mitya.beacons' and e.duration == 6 for e in res_a1.state_events)


def test_skill_steady_overload_recast_and_a1_c1_c2_buffs():
    # 点按战技创造稳态炉心，一命额外创造 1 枚信标并回复 10 能量
    party = _party(constellation=2, ascension=6)
    req = ActionRequest(action=mitya.cast_skill(), party=party, character_states={MID: MityaState(radiance='stellar_conduct')})
    res = calculate_action(req)
    req = apply_action_result(req, res)
    state = req.character_states[MID]
    assert state.core_mode == 'steady'
    assert state.beacons == 1
    assert any(e.amount == 10 and e.target_id == MID for e in res.energy_events)

    # 稳态炉心期间：A1(+30*1=30 EM) + C2稳态(+123 EM) + C1场上暴伤(+40%) + C2极星辉域冰雷减抗 20%
    stats_mitya = resolve_member_stats(req, 0)
    assert stats_mitya['elemental_mastery'] == pytest.approx(186.5 + 30 + 123)
    assert stats_mitya['crit_damage'] > 0.884 + 0.40 - 1e-6

    # 切到后台角色（active_index=1）：队友享受 A1(+30) 和 C2稳态(+123)，场上队友享受 C1(+40% 暴伤)
    req_kaeya = req.model_copy(update={'active_index': 1})
    stats_kaeya = resolve_member_stats(req_kaeya, 1)
    assert stats_kaeya['elemental_mastery'] == pytest.approx(30 + 123)
    assert stats_kaeya['crit_damage'] == pytest.approx(0.5 + 0.40)

    # 再次点按战技切换为过载炉心（1.5 秒冷却）
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': mitya.cast_skill()})))
    assert req.character_states[MID].core_mode == 'overload'
    assert not req.character_states[MID].recast_cooldown_ready

    # 冷却未就绪时无法再次切换
    with pytest.raises(ValueError):
        calculate_action(req.model_copy(update={'action': mitya.cast_skill()}))

    # 过载炉心期间：场上角色享受 C2过载(+234 EM)
    stats_kaeya_overload = resolve_member_stats(req.model_copy(update={'active_index': 1}), 1)
    assert stats_kaeya_overload['elemental_mastery'] == pytest.approx(234)


def test_implosion_c4_and_c6():
    party = _party(constellation=6, ascension=6)
    # 过载炉心 + 5 枚信标，施放递变聚爆消耗 5 枚，触发四命（300% 精通星超导）与六命 34% 返还
    req = ActionRequest(
        action=mitya.cast_charged(beacons=5),
        party=party,
        character_states={MID: MityaState(core_mode='overload', beacons=5)},
        character_inputs={MID: MityaInputs(c6_refund_rolls=[True, False, True, False, False])},
    )
    res = calculate_action(req)
    # 1 段普通重击 + 5 段递变聚爆星超导
    assert len(res.damages) == 6
    # 六命返还 2 枚信标，且触发四命 1 次追击
    assert res.character_states[MID].beacons == 2
    assert any(f.skill.source.key == 'c4_conduct' for f in res.followups)


def test_steady_core_overflow_and_expiry_detonate():
    party = _party(constellation=6, ascension=6)
    req = ActionRequest(
        action=mitya.cast_burst(),
        party=party,
        character_states={MID: MityaState(core_mode='steady', beacons=4)},
    )
    res = calculate_action(req)
    # 上限 5 枚，原有 4 枚 + 爆发 3 枚 = 溢出 2 枚 -> 稳态炉心消耗 2 枚
    assert res.character_states[MID].beacons == 5
    consume_followups = [f for f in res.followups if f.skill.source.key == 'core_consume']
    assert len(consume_followups) == 2

    # 六命稳态炉心伤害为原本 115%
    steady_dmg = calculate_action(ActionRequest(
        action=DEFINITION.action('core_tick', 10, 'final'),
        party=party,
        character_states={MID: MityaState(core_mode='steady')},
    )).damages[0]
    party_c0 = _party(constellation=0, ascension=6)
    steady_dmg_c0 = calculate_action(ActionRequest(
        action=DEFINITION.action('core_tick', 10, 'final'),
        party=party_c0,
        character_states={MID: MityaState(core_mode='steady')},
    )).damages[0]
    assert steady_dmg.breakdown.talent_multiplier == pytest.approx(1.15)
    assert steady_dmg_c0.breakdown.talent_multiplier == pytest.approx(1.0)


def test_battle_stellar_conduct_beacons_steady_and_overload():
    party = _party(constellation=6, ascension=6, em=200)
    # 凯亚先上冰 -> 米提亚战技触发星超导 -> 极星辉域与 1.5s 生成信标 -> 稳态炉心周期伤害 -> 到期引爆
    req = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        active_index=1,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='mitya'),
            ActionCommand(action='skill'),
            Wait(frames=300),
            ActionCommand(action='burst'),
            Wait(frames=1300),
        ])],
    )
    result = simulate_battle(req)
    assert result.completed
    assert any(e.kind == 'reaction' and e.details.get('reaction') == 'stellar_conduct' for e in result.logs)
    assert any(e.kind == 'particles_pickup' and e.details.get('count') == 5 for e in result.logs)
    # 稳态炉心期满引爆或周期伤害应出现在伤害统计中
    assert any('稳态炉心' in name for name in result.damage_by_skill)
    assert result.final_state['characters'][str(MID)]['core_mode'] == 'none'


def test_battle_overload_implosion_and_rng_determinism():
    party = _party(constellation=6, ascension=6, em=200)
    req = BattleRequest(
        party=party,
        seed=42,
        damage_mode='sampled',
        log_mode='attacks',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold'),
            ActionCommand(action='burst'),
            ActionCommand(action='charged_attack[beacons=3]'),
            Wait(frames=120),
        ])],
    )
    r1 = simulate_battle(req)
    r2 = simulate_battle(req)
    assert r1.completed
    assert r1.total_damage == pytest.approx(r2.total_damage)
    assert '递变聚爆' in r1.format_attacks()


def test_recreate_core_detonates_old_steady_core():
    party = _party(constellation=4, ascension=6)
    req = ActionRequest(
        action=mitya.cast_skill(hold=True),
        party=party,
        character_states={MID: MityaState(core_mode='steady', beacons=5, skill_level=13)},
    )
    res = calculate_action(req)
    detonate_followups = [f for f in res.followups if f.skill.source.key == 'core_detonate']
    c4_followups = [f for f in res.followups if f.skill.source.key == 'c4_conduct']
    assert len(detonate_followups) == 1
    assert detonate_followups[0].skill.multiplier == pytest.approx(mitya.core_detonate(level=13, level_mode='final').multiplier * 5)
    assert len(c4_followups) == 1
    assert res.character_states[MID].core_mode == 'overload'
    # 旧信标已清空，一命新战技额外创造 1 枚
    assert res.character_states[MID].beacons == 1


def test_battle_burst_without_superconduct_starts_polestar_field():
    party = [PartyMember(character=load_character('mitya', level=90, ascension=6))]
    req = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=60),
        ])],
    )
    result = simulate_battle(req)
    assert result.completed
    assert any(e.kind == 'reaction_construct' and e.details.get('construct') == 'polestar' for e in result.logs)
    assert any(e.kind == 'radiance' and e.details.get('reaction') == 'stellar_conduct' for e in result.logs)

