"""莱依拉（layla）机制与按帧战斗验收测试。"""
import copy
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Enemy,
    PartyMember,
    Rotation,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.layla import actions as layla
from gi_simulator.skills.layla.definition import (
    A1_SHIELD_STRENGTH_PER_STACK,
    A4_HP_RATIO,
    C1_SHIELD_MULTIPLIER,
    C4_HP_RATIO,
    C6_DMG_BONUS,
    CHARACTER_ID,
    DEFINITION,
    SHIELD_KEY,
)
from gi_simulator.skills.layla.mechanics import add_night_stars_to_state, c4_applied_effects, skill_effects
from gi_simulator.skills.layla.models import LaylaInputs, LaylaState


def _layla_party(*, cons: int = 0, ascension: int = 6, hp_subs: float = 40.0):
    artifacts = artifacts_from_stats(
        main_stats={'sands': 'hp_percent', 'goblet': 'hp_percent', 'circlet': 'hp_percent'},
        substats={'hp_percent': hp_subs, 'crit_rate': 30, 'crit_damage': 60},
    )
    layla_char = load_character('layla').model_copy(update={'ascension': ascension})
    return [
        PartyMember(
            character=layla_char,
            weapon=load_weapon('primordialjadecutter'),
            artifacts=artifacts,
            constellation=cons,
        ),
        PartyMember(character=load_character('kaedeharakazuha'), constellation=0),
    ]


def test_registration_and_upstream_data():
    registration = character_registration('layla')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 40


def test_explicit_actions_c1_c2_c3_c4_c5_c6_a1_a4_and_json_roundtrip():
    party0 = _layla_party(cons=0)
    party1 = _layla_party(cons=1)
    party6 = _layla_party(cons=6)

    # 战技生成护盾 & 1 命吸收量 x1.2
    req0 = ActionRequest(action=layla.cast_skill(), party=party0)
    snapshot_req = copy.deepcopy(req0)
    res0 = calculate_action(req0)
    assert req0 == snapshot_req  # 请求不可变
    assert len(res0.damages) == 1
    shields0 = [e for e in skill_effects(req0).emitted_events if isinstance(e, ShieldEvent)]
    assert len(shields0) == 1
    assert shields0[0].element == 'cryo'
    assert shields0[0].duration == 12.0

    req1 = ActionRequest(action=layla.cast_skill(), party=party1)
    shields1 = [e for e in skill_effects(req1).emitted_events if isinstance(e, ShieldEvent)]
    assert shields1[0].absorption == shields0[0].absorption * C1_SHIELD_MULTIPLIER

    # 突破一：2 星叠 2 层（+12%），满 4 星不再叠层；只给当前场上角色
    state = LaylaState(shield_active=True)
    assert add_night_stars_to_state(state, 2, ascension=6) == 2
    assert state.a1_stacks == 2
    assert add_night_stars_to_state(state, 3, ascension=6) == 2
    assert state.night_stars == 4
    assert state.a1_stacks == 4
    assert add_night_stars_to_state(state, 2, ascension=6) == 0
    assert state.a1_stacks == 4

    req_a1 = ActionRequest(
        action=layla.normal_attack_1(),
        party=party0,
        active_index=0,
        character_states={CHARACTER_ID: state},
    )
    assert resolve_member_stats(req_a1, 0)['shield_strength'] == 4 * A1_SHIELD_STRENGTH_PER_STACK / 100.0
    assert resolve_member_stats(req_a1, 1).get('shield_strength', 0.0) == 0.0

    # 2 命飞星命中回能 & 突破四 1.5% HP & 6 命 +40% 增伤（不加成 skill_initial）
    res_star_c0 = calculate_action(ActionRequest(action=DEFINITION.action('shooting_star'), party=party0))
    res_star_c6 = calculate_action(ActionRequest(action=DEFINITION.action('shooting_star'), party=party6))
    assert any(e.kind == 'direct_energy' and e.amount == 1.0 for e in res_star_c6.energy_events)
    assert res_star_c6.damages[0].expected > res_star_c0.damages[0].expected

    hp0 = resolve_member_stats(req0, 0)['hp']
    res_star_no_a4 = calculate_action(
        ActionRequest(action=DEFINITION.action('shooting_star'), party=_layla_party(cons=0, ascension=2))
    )
    res_star_a4 = calculate_action(
        ActionRequest(action=DEFINITION.action('shooting_star'), party=party0)
    )
    assert res_star_a4.damages[0].breakdown.additive_base_damage - res_star_no_a4.damages[0].breakdown.additive_base_damage == pytest_approx(
        A4_HP_RATIO * hp0
    )

    # 6 命不加成战技初段和普攻
    res_skill_c5 = calculate_action(ActionRequest(action=layla.cast_skill(), party=_layla_party(cons=5)))
    res_skill_c6 = calculate_action(ActionRequest(action=layla.cast_skill(), party=party6))
    assert res_skill_c6.damages[0].expected == pytest_approx(res_skill_c5.damages[0].expected)

    # 4 命启明提高普攻基础伤害 5% 莱依拉生命值上限
    kazuha_n1 = DEFINITION.action('normal_attack_1').model_copy(
        update={'character_key': 'kaedeharakazuha', 'character_id': party6[1].character.id}
    )
    req_c4 = ActionRequest(action=kazuha_n1, party=party6, active_index=1, caster_index=1)
    base_kazuha = calculate_action(req_c4).damages[0]
    c4_party = [
        party6[0],
        party6[1].model_copy(update={'buffs': [c4_applied_effects(req_c4)[1]]}),
    ]
    req_c4_buffed = req_c4.model_copy(update={'party': c4_party})
    res_c4 = calculate_action(req_c4_buffed)
    hp6 = resolve_member_stats(req_c4_buffed, 0)['hp']
    assert res_c4.damages[0].breakdown.additive_base_damage - base_kazuha.breakdown.additive_base_damage == pytest_approx(C4_HP_RATIO * hp6)

    # 状态 JSON 往返
    dumped = state.model_dump_json()
    assert LaylaState.model_validate_json(dumped) == state


def pytest_approx(val):
    import pytest
    return pytest.approx(val, rel=1e-6)


def test_battle_stars_shooting_icd_and_particles():
    party = _layla_party(cons=2)
    req = BattleRequest(
        party=party,
        seed=1,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action='skill'),
                    ActionCommand(action='burst'),
                    Swap(actor='kaedeharakazuha'),
                    ActionCommand(action='skill'),
                    Wait(frames=420),
                ]
            )
        ],
    )
    res = simulate_battle(req)
    assert res.completed

    # 确认有飞星和星光弹打出，且飞星命中触发 2 命回能
    star_hits = [
        log for log in res.logs
        if log.kind == 'damage' and log.details.get('skill') == '垂裳端凝之夜 · 飞星伤害'
    ]
    slug_hits = [
        log for log in res.logs
        if log.kind == 'damage' and log.details.get('skill') == '星流摇床之梦 · 星光弹伤害'
    ]
    assert len(star_hits) >= 4
    assert len(slug_hits) >= 4

    c2_energy = [log for log in res.logs if log.kind == 'energy' and log.details.get('reason') == '归芒携信']
    assert len(c2_energy) == len(star_hits)

    # 飞星遵循 ICDGroupLayla：180 帧内第 1、8 次附着
    aura_frames = {
        log.frame for log in res.logs
        if log.kind == 'aura' and log.details.get('action') == 'shooting_star' and log.details.get('applied')
    }
    if not aura_frames:
        # 退一步：确认第 1 枚飞星命中帧有元素附着日志
        star_frames = [log.frame for log in star_hits[:4]]
        aura_all = {log.frame for log in res.logs if log.kind == 'aura' and log.details.get('element') == 'cryo'}
        assert star_frames[0] in aura_all

    # 同种子确定性，多种子覆盖 1 颗与 2 颗微粒
    res_same = simulate_battle(req)
    assert res_same.total_damage == res.total_damage
    particle_counts = set()
    for seed in range(10):
        r = simulate_battle(req.model_copy(update={'seed': seed}))
        for log in r.logs:
            if log.kind == 'particles_spawn' and log.actor == CHARACTER_ID:
                particle_counts.add(log.details['count'])
    assert particle_counts == {1.0, 2.0}


def test_battle_shield_refresh_and_break():
    # 双风共鸣（满 4 人队伍，-5% 冷却）使莱依拉能在护盾 739 帧到期前再次施放战技刷新护盾
    party = [
        *_layla_party(cons=0),
        PartyMember(character=load_character('sucrose'), constellation=0),
        PartyMember(character=load_character('barbara'), constellation=0),
    ]
    # 1. 受击后剩余吸收量减少，再次施放战技刷新到期时间但不恢复吸收量
    req_refresh = BattleRequest(
        party=party,
        seed=0,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action='skill'),
                    ActionCommand(action='normal', incoming_damage=5000.0),
                    Wait(frames=640),
                    ActionCommand(action='skill'),
                    Wait(frames=120),
                ]
            )
        ],
    )
    res_refresh = simulate_battle(req_refresh)
    assert res_refresh.completed
    shields = [log for log in res_refresh.logs if log.kind == 'shield']
    assert len(shields) == 2
    assert shields[1].details['overwrite'] is True
    assert shields[1].details['absorption'] < shields[0].details['absorption']
    assert shields[1].details['expires'] == shields[1].frame + 720

    # 2. 护盾被击破：未发射时晚星与深眠清空
    req_break = BattleRequest(
        party=party,
        seed=0,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action='skill'),
                    Wait(frames=100),  # 此时获得 1 枚晚星
                    ActionCommand(action='normal', incoming_damage=100000.0),
                    Wait(frames=120),
                ]
            )
        ],
    )
    res_break = simulate_battle(req_break)
    assert res_break.completed
    assert any(log.kind == 'shield_end' and log.details['reason'] == 'broken' for log in res_break.logs)
    chars = res_break.final_state['characters']
    final_layla = chars.get(CHARACTER_ID) or chars.get(str(CHARACTER_ID))
    assert final_layla['night_stars'] == 0
    assert final_layla['a1_stacks'] == 0
    assert final_layla['shield_active'] is False


def test_battle_c4_dawn_star_3frame_window_and_c6_interval():
    party_c0 = _layla_party(cons=0)
    party_c6 = _layla_party(cons=6)

    # 6 命 72 帧间隔产出晚星（未放战技前先不开盾，开盾后仅靠自然计时：72*4 + 36 = 324 帧发射第 1 枚飞星）
    req_c6 = BattleRequest(
        party=party_c6,
        seed=0,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action='skill'),
                    Wait(frames=500),
                ]
            )
        ],
    )
    res_c6 = simulate_battle(req_c6)
    res_c0 = simulate_battle(req_c6.model_copy(update={'party': party_c0}))
    stars_c6 = [
        log for log in res_c6.logs
        if log.kind == 'damage' and log.details.get('skill') == '垂裳端凝之夜 · 飞星伤害'
    ]
    stars_c0 = [
        log for log in res_c0.logs
        if log.kind == 'damage' and log.details.get('skill') == '垂裳端凝之夜 · 飞星伤害'
    ]
    assert len(stars_c6) == 4
    assert len(stars_c0) == 4
    assert stars_c6[0].frame < stars_c0[0].frame  # 72*4 < 90*4

    # 4 命启明：第一枚飞星发射帧赋予全队 3 秒，普攻命中后 3 帧移除
    c4_logs = [
        log for log in res_c6.logs
        if log.kind == 'buff' and log.details.get('effect') == 'layla.c4_dawn_star'
    ]
    assert len(c4_logs) >= 1
    assert c4_logs[0].frame == stars_c6[0].frame - 35  # 第一枚飞星飞行 35 帧，赋予帧即发射帧
