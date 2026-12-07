"""character noelle: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Enemy,
    HealthEvent,
    HitContext,
    PartyMember,
    Rotation,
    ShieldEndEvent,
    ShieldEvent,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import NOELLE
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.noelle import actions as noelle
from gi_simulator.skills.noelle.definition import DEFINITION
from gi_simulator.skills.noelle.mechanics import build_effects, expire_in_place, expire_shield
from gi_simulator.skills.noelle.models import NoelleHitInputs, NoelleState


def _noelle_member(cons=0, ascension=6, talents=None):
    return PartyMember(
        character=load_character('noelle', level=90, ascension=ascension),
        constellation=cons,
        talents=talents or {'normal': 10, 'skill': 10, 'burst': 10},
    )


def test_registration_and_upstream_data():
    registration = character_registration('noelle')
    assert registration.character_id == NOELLE.character_id
    assert registration.energy_max == 60
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers_and_c3_c5():
    enemy = Enemy(level=90, resistance=10)
    party_c0 = [_noelle_member(cons=0)]
    party_c3 = [_noelle_member(cons=3)]
    party_c5 = [_noelle_member(cons=5)]

    stats = resolve_member_stats(ActionRequest(party=party_c0, action=noelle.DEFINITION.action('normal_attack_1')), 0)
    n1 = calculate_action(ActionRequest(party=party_c0, enemy=enemy, action=noelle.DEFINITION.action('normal_attack_1'))).damages[0]
    n1_mult = DEFINITION.parameter('combat1', 'param1', 10)
    def_mult = (90 + 100) / ((90 + 100) + (90 + 100))
    res_mult = 1 - 0.10
    expected_n1 = stats['attack'] * n1_mult * (1 + stats['crit_rate'] * stats['crit_damage']) * def_mult * res_mult
    assert n1.expected == pytest.approx(expected_n1)

    skill_c0 = calculate_action(ActionRequest(party=party_c0, enemy=enemy, action=noelle.cast_skill()))
    skill_c3 = calculate_action(ActionRequest(party=party_c3, enemy=enemy, action=noelle.cast_skill()))
    assert skill_c3.damages[0].expected > skill_c0.damages[0].expected

    burst_c0 = calculate_action(ActionRequest(party=party_c0, enemy=enemy, action=noelle.cast_burst()))
    burst_c5 = calculate_action(ActionRequest(party=party_c5, enemy=enemy, action=noelle.cast_burst()))
    assert len(burst_c0.damages) == 2
    assert burst_c5.damages[0].expected > burst_c0.damages[0].expected
    assert burst_c5.damages[1].expected > burst_c0.damages[1].expected


def test_skill_shield_and_healing_c0_c1():
    party_c0 = [_noelle_member(cons=0), PartyMember(character=load_character('bennett'), constellation=0)]
    req_c0 = ActionRequest(party=party_c0, action=noelle.cast_skill())
    effects_skill = build_effects(req_c0)
    shields = [e for e in effects_skill.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields) == 1
    stats = resolve_member_stats(req_c0, 0)
    expected_abs = DEFINITION.named_parameter('shield_flat', 10) + DEFINITION.named_parameter('shield_def_percent', 10) * stats['defense']
    assert shields[0].element == 'geo'
    assert shields[0].duration == 12.0
    assert shields[0].absorption == pytest.approx(expected_abs)

    res_skill = calculate_action(req_c0)
    req_c0 = apply_action_result(req_c0, res_skill)
    assert req_c0.character_states[NOELLE.character_id].shield_active is True

    # 0 命未显式触发时不治疗，显式触发时治疗全队
    req_no_heal = req_c0.model_copy(update={
        'action': noelle.DEFINITION.action('normal_attack_1'),
        'hit_contexts': [HitContext(hit=True, character_inputs={NOELLE.character_id: NoelleHitInputs(heal_triggered=False)})],
    })
    assert len(calculate_action(req_no_heal).healings) == 0

    req_heal = req_c0.model_copy(update={
        'action': noelle.DEFINITION.action('normal_attack_1'),
        'hit_contexts': [HitContext(hit=True, character_inputs={NOELLE.character_id: NoelleHitInputs(heal_triggered=True)})],
    })
    res_heal = calculate_action(req_heal)
    assert len(res_heal.healings) == 2
    expected_heal = DEFINITION.named_parameter('heal_flat', 10) + DEFINITION.named_parameter('heal_def_percent', 10) * stats['defense']
    assert res_heal.healings[0].healing.amount == pytest.approx(expected_heal)

    # 1 命同时处于大扫除与护心铠状态时，概率提升至 100%（无需 hit_inputs 即可治疗）
    party_c1 = [_noelle_member(cons=1), PartyMember(character=load_character('bennett'), constellation=0)]
    req_c1 = ActionRequest(party=party_c1, action=noelle.cast_skill())
    req_c1 = apply_action_result(req_c1, calculate_action(req_c1))
    req_c1 = apply_action_result(req_c1, calculate_action(req_c1.model_copy(update={'action': noelle.cast_burst()})))
    req_c1 = req_c1.model_copy(update={'action': noelle.DEFINITION.action('normal_attack_1'), 'hit_contexts': [HitContext(hit=True)]})
    assert len(calculate_action(req_c1).healings) == 2


def test_burst_def_to_atk_c6_and_unoverridable_infusion():
    party_c0 = [_noelle_member(cons=0), PartyMember(character=load_character('bennett'), constellation=6)]
    party_c6 = [_noelle_member(cons=6), PartyMember(character=load_character('bennett'), constellation=6)]

    req_c0 = ActionRequest(party=party_c0, action=noelle.cast_burst())
    def_c0 = resolve_member_stats(req_c0, 0, non_extra=True)['defense']
    res_c0 = calculate_action(req_c0)
    req_c0 = apply_action_result(req_c0, res_c0)
    state_c0 = req_c0.character_states[NOELLE.character_id]
    assert state_c0.burst_active is True
    assert state_c0.burst_flat_attack == pytest.approx(def_c0 * DEFINITION.named_parameter('burst_def_to_atk', 10))

    # 切人后仍保留大扫除状态
    req_c0 = req_c0.model_copy(update={'active_index': 1})
    assert req_c0.character_states[NOELLE.character_id].burst_active is True

    # 切回诺艾尔：普攻与重击均为岩元素，不被班尼特 6 命覆盖
    req_c0 = req_c0.model_copy(update={'active_index': 0, 'action': noelle.DEFINITION.action('normal_attack_1')})
    eff_na = build_effects(req_c0)
    assert eff_na.damages[0].element.name == 'GEO'

    # 6 命：13 级大扫除 + 50% 防御转攻击
    req_c6 = ActionRequest(party=party_c6, action=noelle.cast_burst())
    def_c6 = resolve_member_stats(req_c6, 0, non_extra=True)['defense']
    req_c6 = apply_action_result(req_c6, calculate_action(req_c6))
    state_c6 = req_c6.character_states[NOELLE.character_id]
    assert state_c6.burst_flat_attack == pytest.approx(def_c6 * (DEFINITION.named_parameter('burst_def_to_atk', 13) + 0.5))


def test_c2_charged_bonus_and_c4_shield_explode():
    party_c0 = [_noelle_member(cons=0)]
    party_c2 = [_noelle_member(cons=2)]
    res_c0 = calculate_action(ActionRequest(party=party_c0, action=noelle.cast_charged_attack(final=1)))
    res_c2 = calculate_action(ActionRequest(party=party_c2, action=noelle.cast_charged_attack(final=1)))
    # 0 命无伤害加成，2 命 +15% 重击伤害加成
    assert res_c2.damages[0].expected == pytest.approx(res_c0.damages[0].expected * 1.15)

    # 4 命护心铠到期触发 400% 攻击力岩元素伤害
    party_c4 = [_noelle_member(cons=4)]
    req_c4 = ActionRequest(party=party_c4, action=noelle.cast_skill())
    req_c4 = apply_action_result(req_c4, calculate_action(req_c4))
    res_expire = expire_shield(req_c4)
    assert req_c4.character_states[NOELLE.character_id].shield_active is False
    assert len(res_expire.damages) == 1
    assert res_expire.damages[0].multiplier == 4.0
    assert res_expire.damages[0].element.name == 'GEO'
    assert res_expire.damages[0].damage_type == 'skill'


def test_a1_low_hp_shield():
    from gi_simulator.skills.noelle.mechanics import on_health_events
    from gi_simulator.models.actions import ActionEffects

    party = [_noelle_member(cons=0, ascension=6), PartyMember(character=load_character('bennett'), constellation=0)]
    req = ActionRequest(party=party, active_index=1, action=noelle.cast_skill(), character_states={NOELLE.character_id: NoelleState()})
    stats = resolve_member_stats(req, 0)
    effects = ActionEffects()
    bennett_id = party[1].character.id
    on_health_events(
        req,
        [HealthEvent(target_id=bennett_id, source_id=bennett_id, reason='damage', before=10000, after=2500, maximum=10000, theoretical=-7500, effective=-7500)],
        effects,
    )
    shields = [e for e in effects.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields) == 1
    assert shields[0].absorption == pytest.approx(stats['defense'] * 4.0)
    assert shields[0].duration == 20.0
    assert req.character_states[NOELLE.character_id].a1_icd_active is True

    # 冷却中不重复触发
    effects2 = ActionEffects()
    on_health_events(
        req,
        [HealthEvent(target_id=bennett_id, source_id=bennett_id, reason='damage', before=2500, after=2000, maximum=10000, theoretical=-500, effective=-500)],
        effects2,
    )
    assert len(effects2.emitted_events) == 0


def test_battle_a4_cd_reduction_c4_expire_and_burst_no_icd():
    party = [_noelle_member(cons=4, ascension=6)]
    res = simulate_battle(
        BattleRequest(
            party=party,
            equipment_states={'noelle': {'energy': 60}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='noelle', action='skill'),
                        ActionCommand(actor='noelle', action='burst'),
                        ActionCommand(actor='noelle', action='normal'),
                        ActionCommand(actor='noelle', action='normal'),
                        ActionCommand(actor='noelle', action='normal'),
                        ActionCommand(actor='noelle', action='normal'),
                        Wait(frames=720),
                    ]
                )
            ],
        )
    )
    assert res.completed is True
    assert res.error is None
    # 突破四：4 次普攻命中减少护心铠 60 帧冷却（6 + 1440 - 60 = 1386）
    assert res.final_state['cooldowns'][f'{NOELLE.character_id}.skill'] == 1386
    # 四命：护心铠第 720 帧到期触发爆炸
    c4_logs = [log for log in res.logs if getattr(log, 'kind', None) == 'damage' and '之后会扫干净的' in log.details.get('skill', '')]
    assert len(c4_logs) == 1
    assert c4_logs[0].frame == 720
