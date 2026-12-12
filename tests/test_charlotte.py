"""夏洛蒂（charlotte）机制与按帧战斗验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.charlotte import (
    CHARACTER_ID,
    CharlotteInputs,
    CharlotteState,
    cast_burst,
    cast_skill,
    cast_skill_hold,
    spiritbreath_thorn,
)


def _party(*, cons: int = 0, ascension: int = 6, others: tuple[str, ...] = ('kamisatoayaka', 'kaedeharakazuha', 'sangonomiyakokomi')):
    party = [
        PartyMember(
            character=load_character('charlotte', level=90, ascension=ascension),
            constellation=cons,
            talents={'normal': 10, 'skill': 10, 'burst': 10},
        )
    ]
    for key in others:
        party.append(PartyMember(
            character=load_character(key, level=90, ascension=6),
            talents={'normal': 10, 'skill': 10, 'burst': 10},
        ))
    return party


def test_registration_and_upstream_data():
    registration = character_registration('charlotte')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 80
    assert registration.constellation_id == 8801


def test_component_damage_types_and_talent_upgrades():
    assert spiritbreath_thorn().damage_type == 'charged'
    req = ActionRequest(party=_party(cons=5), action=cast_skill(level=10), caster_index=0)
    res = calculate_action(req)
    assert res.damages[0].breakdown.effective_talent_level == 13
    # C5 raises skill level from 10 to 13
    req_c0 = ActionRequest(party=_party(cons=0), action=cast_skill(level=10), caster_index=0)
    assert calculate_action(req_c0).damages[0].expected < res.damages[0].expected


def test_normal_persist_hits_when_cancelled_early():
    for cancel in ('skill', 'burst', 'dash'):
        req = BattleRequest(
            party=[{'character': 'charlotte', 'constellation': 0}],
            rotations=[Rotation(steps=[
                ActionCommand(action='normal_attack_1'),
                ActionCommand(action=cancel),
                Wait(frames=60),
            ])],
        )
        res = simulate_battle(req)
        assert res.completed, (cancel, res.error)
        n1_hits = [e for e in res.logs if e.kind == 'damage' and '一段伤害' in e.details.get('skill', '')]
        assert len(n1_hits) == 1, cancel
        assert n1_hits[0].frame == 13


def test_charged_attack_windups_and_spiritbreath_thorn():
    # Normal -> CA (14f windup -> hit at 67-14=53), Skill tap -> CA (8f -> 59), Burst -> CA (3f -> 64), Dash -> CA (0f -> 67)
    # Spiritbreath Thorn fires 30f after CA hit, with 6s (361f) ICD.
    req = BattleRequest(
        party=[{'character': 'charlotte', 'constellation': 0}],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='dash'),
            ActionCommand(action='charged_attack'),
            Wait(frames=400),
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            ActionCommand(action='charged_attack'),
            Wait(frames=120),
        ])],
    )
    res = simulate_battle(req)
    assert res.completed, res.error
    ca_frames = [e.frame for e in res.logs if e.kind == 'damage' and '重击伤害' in e.details.get('skill', '')]
    thorn_frames = [e.frame for e in res.logs if e.kind == 'damage' and '灵息之刺' in e.details.get('skill', '')]
    assert len(ca_frames) == 4
    # First CA after normal: 23 (N1->CA? N1->CA is 25, so 25 + 53 = 78)
    # Second CA after dash: within 6s ICD so no second thorn immediately
    # Third CA after tap skill & 400f wait: triggers second thorn
    assert len(thorn_frames) == 2
    assert thorn_frames[0] == ca_frames[0] + 30
    assert thorn_frames[1] == ca_frames[2] + 30


def test_skill_mark_replacement_and_continuous_icd():
    # Override skill cooldown to 120f to test replacing an active snappy mark with focused mark.
    req = BattleRequest(
        party=[{'character': 'charlotte', 'constellation': 0}],
        timing_profile={
            'charlotte.skill': {'cooldown_frames': 120.0},
            'charlotte.skill_hold': {'cooldown_frames': 120.0},
        },
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=150),  # Snappy hits at 31; 1st tick at 121 (attaches 1U)
            ActionCommand(action='skill[hold=1]'),
            Wait(frames=800),
        ])],
    )
    res = simulate_battle(req)
    assert res.completed, res.error
    snappy_ticks = [e for e in res.logs if e.kind == 'damage' and '瞬时剪影' in e.details.get('skill', '')]
    focused_ticks = [e for e in res.logs if e.kind == 'damage' and '聚焦印象' in e.details.get('skill', '')]
    # Old snappy mark keeps ticking (121, 211, 301) until the hold hits at 311 and replaces it (8 ticks)
    assert [e.frame for e in snappy_ticks] == [121, 211, 301]
    assert len(focused_ticks) == 8
    # Continuous ICD across mark types (12s, alternating [1, 0, 1, 0, ...]):
    # the three snappy ticks use seq 1, 0, 1, so focused tick 1 is 0 (no aura) and focused tick 2 is 1 (applies cryo).
    aura_frames = [e.frame for e in res.logs if e.kind == 'aura' and e.actor == CHARACTER_ID]
    assert focused_ticks[0].frame not in aura_frames
    assert focused_ticks[1].frame in aura_frames


def test_a4_fontaine_and_non_fontaine_bonuses():
    # 1 Fontaine teammate (furina) + 2 non-Fontaine (kazuha, ayaka)
    req_mixed = ActionRequest(
        party=_party(cons=0, others=('furina', 'kaedeharakazuha', 'kamisatoayaka')),
        action=cast_skill(),
        caster_index=0,
    )
    from gi_simulator.engine.member_stats import resolve_member_stats
    stats = resolve_member_stats(req_mixed, 0)
    assert stats['healing_bonus'] == pytest.approx(0.05)
    res_mixed = calculate_action(req_mixed)
    assert res_mixed.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.10)


def test_c2_multi_target_and_c4_unlimited_damage_vs_limited_energy():
    # C2 with targets=3 -> +30% ATK
    req_c2 = ActionRequest(
        party=_party(cons=2),
        action=cast_skill_hold(targets=3),
        caster_index=0,
        character_inputs={CHARACTER_ID: CharlotteInputs(skill_targets=3)},
    )
    res_c2 = calculate_action(req_c2)
    assert any(
        eff.buff.attack_percent == pytest.approx(0.30)
        for eff in res_c2.applied_effects
    )

    # C4: 9 burst/kamera hits against marked enemy -> all 9 get +10% DMG, only first 5 restore 2 energy
    req_c4 = BattleRequest(
        party=[{'character': 'charlotte', 'constellation': 4}],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[hold=1]'),
            ActionCommand(action='burst'),
            Wait(frames=300),
        ])],
    )
    res_c4 = simulate_battle(req_c4)
    assert res_c4.completed, res_c4.error
    c4_energy = [e for e in res_c4.logs if e.kind == 'energy' and e.details.get('reason') == 'c4']
    assert len(c4_energy) == 5
    # All 8 kamera ticks should have the C4 +10% buff in buff_usages
    kamera_logs = [e for e in res_c4.logs if e.kind == 'damage' and '相机伤害' in e.details.get('skill', '')]
    assert len(kamera_logs) == 8
    for log in kamera_logs:
        assert any('以督促为责任' in u.get('name', '') for u in log.details.get('buff_usages', []))


def test_mark_applies_on_hit_not_on_cast():
    # 先爆发再长按战技：长按第 112 帧命中前的相机跳伤没有印记，不吃 4 命增伤与回能。
    res = simulate_battle(BattleRequest(
        party=[{'character': 'charlotte', 'constellation': 4}],
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'), ActionCommand(action='skill[hold=1]'), Wait(frames=300),
        ])],
    ))
    assert res.completed, res.error
    hit = next(e.frame for e in res.logs if e.kind == 'damage' and '长按拍照' in e.details.get('skill', ''))
    ticks = [e for e in res.logs if e.kind == 'damage' and '相机伤害' in e.details.get('skill', '')]
    boosted = [any('以督促为责任' in u.get('name', '') for u in e.details.get('buff_usages', [])) for e in ticks]
    assert boosted == [e.frame > hit for e in ticks]
    assert 0 < sum(boosted) < len(ticks)


def test_c6_coordinated_and_c1_verification_response():
    req = BattleRequest(
        party=[
            {'character': 'charlotte', 'constellation': 6},
            {'character': 'kamisatoayaka', 'constellation': 0},
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[hold=1]'),
            Swap(actor='kamisatoayaka'),
            ActionCommand(action='normal'),
            Wait(frames=400),
        ])],
    )
    res = simulate_battle(req)
    assert res.completed, res.error
    c6_dmg = [e for e in res.logs if e.kind == 'damage' and '协同攻击' in e.details.get('skill', '')]
    assert len(c6_dmg) == 1
    # C6 heal triggers C1 on active character (Ayaka) -> 1 C6 heal + 4 C1 ticks = 5 heals
    heals = [e for e in res.logs if e.kind == 'healing' and e.actor == CHARACTER_ID]
    assert len(heals) == 5


def test_state_and_inputs_json_roundtrip():
    state = CharlotteState(mark='focused', c4_energy_count=3, verification_targets=[CHARACTER_ID])
    restored = CharlotteState.model_validate_json(state.model_dump_json())
    assert restored == state
    inputs = CharlotteInputs(skill_targets=2)
    assert CharlotteInputs.model_validate_json(inputs.model_dump_json()) == inputs
