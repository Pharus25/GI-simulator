"""P15 第一批五把四星弓（试作澹月、宗室长弓、弓藏、祭礼弓、暗巷猎手）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    ActionTiming,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import AMBER, FISCHL, YOIMIYA, ZHONGLI
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.alley_hunter.definition import SOURCE as ALLEY_SOURCE
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.prototype_crescent.definition import (
    BUFF_KEY as CRESCENT_BUFF_KEY,
    SOURCE as CRESCENT_SOURCE,
)
from gi_simulator.equipment.weapons.prototype_crescent.mechanics import expire_prototype_crescent
from gi_simulator.equipment.weapons.prototype_crescent.models import PrototypeCrescentInputs
from gi_simulator.equipment.weapons.royal.definition import BOW_MECHANISMS as ROYAL_BOW_MECHANISMS
from gi_simulator.equipment.weapons.sacrificial_sword.definition import BOW_MECHANISMS as SACRIFICIAL_BOW_MECHANISMS
from gi_simulator.equipment.weapons.sacrificial_sword.models import SacrificialInputs
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.amber.definition import DEFINITION as AMBER_DEF
from gi_simulator.skills.fischl.definition import DEFINITION as FISCHL_DEF
from gi_simulator.skills.yoimiya.definition import DEFINITION as YOIMIYA_DEF


def _member(identity, weapon_key, refinement=1, *, always_proc=False, ascension=None):
    character = load_character(identity.key)
    if ascension is not None:
        character = character.model_copy(update={'ascension': ascension})
    weapon = load_weapon(weapon_key, refinement=refinement)
    if always_proc:
        weapon = weapon.model_copy(update={'always_proc': True})
    return PartyMember(character=character, weapon=weapon)


def _battle_member(identity, weapon_key, refinement=5, *, always_proc=False, ascension=None):
    character = load_character(identity.key)
    if ascension is not None:
        character = character.model_copy(update={'ascension': ascension})
    return PartyMember(
        character=character,
        weapon=WeaponBuild(key=weapon_key, refinement=refinement, always_proc=always_proc),
    )


def _expected_atk_scaled_damage(base_req, base_dmg, atk_pct):
    """独立算式：根据基础总攻击力、基础攻击力与攻击力%加成精确计算新期望伤害。"""
    member = base_req.party[0]
    char_base_atk = member.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_base_atk = resolve_weapon_properties(member.weapon)[1]
    base_atk = char_base_atk + weapon_base_atk
    total_atk = resolve_member_stats(base_req, 0)['attack']
    return base_dmg * ((total_atk + base_atk * atk_pct) / total_atk)


def _expected_dmg_bonus_scaled_damage(base_req, base_dmg, base_bonus, extra_bonus):
    """独立算式：根据基础增伤区与额外加算增伤计算期望伤害。"""
    return base_dmg * ((1.0 + base_bonus + extra_bonus) / (1.0 + base_bonus))


def _total_dmg_bonus(req, idx, element):
    stats = resolve_member_stats(req, idx)
    return stats.get('damage_bonus', 0.0) + stats.get(f'{element}_damage_bonus', 0.0)


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('prototypecrescent', [36.0], [72.0]),
        ('royalbow', [8.0], [16.0]),
        ('rust', [40.0], [80.0]),
        ('sacrificialbow', [40.0, 30.0], [80.0, 16.0]),
        ('alleyhunter', [2.0, 20.0, 4.0], [4.0, 40.0, 8.0]),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    record, *_ = read_weapon_data(key)
    assert validator(record['r1'], 1) == pytest.approx(r1_expected)
    assert validator(record['r5'], 5) == pytest.approx(r5_expected)

    tampered = deepcopy(record['r1'])
    tampered['description'] = '描述已篡改'
    with pytest.raises(ValueError):
        validator(tampered, 1)

    r1_summary = summary_builder(validator(record['r1'], 1))
    r5_summary = summary_builder(validator(record['r5'], 5))
    assert r1_summary != r5_summary

    mechanisms = resolve(reg.mechanisms_loader)
    ids = [m['id'] for m in mechanisms]
    assert all(m_id.startswith(f'weapon:{key}.') for m_id in ids)


def test_shared_package_mechanisms_exported():
    assert [m['id'] for m in ROYAL_BOW_MECHANISMS] == [
        'weapon:royalbow.stacks',
        'weapon:royalbow.expiry',
    ]
    assert [m['id'] for m in SACRIFICIAL_BOW_MECHANISMS] == ['weapon:sacrificialbow.reset']


# ---------------------------------------------------------------------------
# 1. 试作澹月 prototypecrescent
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_pct'), [(1, 0.36), (5, 0.72)])
def test_prototype_crescent_weakspot_trigger_and_refinements(refinement, atk_pct):
    # 设 ascension=0 以隔离安柏突破四（同样在命中要害时加攻），单独检验试作澹月数值
    party = [_member(AMBER, 'prototypecrescent', refinement, ascension=0)]
    charged_action = AMBER_DEF.action('charged_attack').model_copy(update={'params': {'hold': 1}})
    weakspot_action = AMBER_DEF.action('charged_attack').model_copy(
        update={'params': {'hold': 1, 'weakspot': 1}}
    )
    base_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=charged_action,
    )
    base_dmg = calculate_action(base_req).damages[0].expected

    # 通过 weakspot=1 触发：本次命中不吃自己触发的增益，后续命中吃到攻击力加成
    weak_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=weakspot_action,
    )
    weak_res = calculate_action(weak_req)
    assert weak_res.damages[0].expected == pytest.approx(base_dmg)

    after_req = apply_action_result(weak_req, weak_res)
    assert after_req.equipment_states[AMBER.character_id].effect(CRESCENT_SOURCE).active is True
    follow_res = calculate_action(after_req)
    assert follow_res.damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(base_req, base_dmg, atk_pct)
    )

    # 到期后恢复基础伤害
    expired_req = expire_prototype_crescent(after_req, AMBER.character_id)
    assert expired_req.equipment_states[AMBER.character_id].effect(CRESCENT_SOURCE).active is False
    assert calculate_action(expired_req).damages[0].expected == pytest.approx(base_dmg)


def test_prototype_crescent_explicit_input_consumed_and_negative_cases():
    party = [_member(AMBER, 'prototypecrescent', 5, ascension=0), _member(ZHONGLI, 'blackcliffpole', 1)]
    charged_action = AMBER_DEF.action('charged_attack').model_copy(update={'params': {'hold': 1}})
    weakspot_action = AMBER_DEF.action('charged_attack').model_copy(
        update={'params': {'hold': 1, 'weakspot': 1}}
    )

    # 显式输入在命中后被消费，即使在后台或非重击也消费且不触发
    off_field_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=1,
        action=charged_action,
        equipment_inputs={
            AMBER.character_id: {CRESCENT_SOURCE: PrototypeCrescentInputs(weak_point_hit=True)}
        },
    )
    after_off = apply_action_result(off_field_req, calculate_action(off_field_req))
    assert AMBER.character_id not in after_off.equipment_states
    assert AMBER.character_id not in after_off.equipment_inputs

    # 普攻带 weak_point_hit=True 不触发
    normal_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=AMBER_DEF.action('normal_attack_1'),
        equipment_inputs={
            AMBER.character_id: {CRESCENT_SOURCE: PrototypeCrescentInputs(weak_point_hit=True)}
        },
    )
    after_normal = apply_action_result(normal_req, calculate_action(normal_req))
    assert AMBER.character_id not in after_normal.equipment_states
    assert AMBER.character_id not in after_normal.equipment_inputs

    # 未命中（hit=False）不触发
    miss_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=weakspot_action,
        hit=False,
    )
    after_miss = apply_action_result(miss_req, calculate_action(miss_req))
    assert AMBER.character_id not in after_miss.equipment_states

    # 前台重击显式输入正例
    on_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=charged_action,
        equipment_inputs={
            AMBER.character_id: {CRESCENT_SOURCE: PrototypeCrescentInputs(weak_point_hit=True)}
        },
    )
    after_on = apply_action_result(on_req, calculate_action(on_req))
    assert after_on.equipment_states[AMBER.character_id].effect(CRESCENT_SOURCE).active is True
    assert AMBER.character_id not in after_on.equipment_inputs


def test_prototype_crescent_duration_expiry_boundary_in_battle():
    party = [_battle_member(AMBER, 'prototypecrescent', 5, ascension=0)]
    base_req = ActionRequest(
        party=[_member(AMBER, 'prototypecrescent', 5, ascension=0)],
        caster_index=0,
        active_index=0,
        action=AMBER_DEF.action('normal_attack_1'),
    )
    base_na = calculate_action(base_req).damages[0].expected
    buffed_na = _expected_atk_scaled_damage(base_req, base_na, 0.72)

    instant_hit = ActionTiming(duration_frames=1.0, hit_frames=[0.0], snapshot_frame=0.0)
    # 第 0 帧命中触发 10 秒 (600 帧) -> 到期帧 600；第 599 帧仍生效，第 600 帧失效
    battle = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(
                        actor=AMBER.character_id,
                        action='charged_attack[hold=1,weakspot=1,travel=0]',
                        timing=instant_hit,
                    ),
                    Wait(frames=598),
                    ActionCommand(
                        actor=AMBER.character_id,
                        action='normal_attack_1[travel=0]',
                        timing=instant_hit,
                    ),
                    ActionCommand(
                        actor=AMBER.character_id,
                        action='normal_attack_1[travel=0]',
                        timing=instant_hit,
                    ),
                ]
            )
        ],
    )
    res = simulate_battle(battle)
    assert res.completed, res.error
    na_logs = [e for e in res.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1']
    assert [e.frame for e in na_logs] == [599, 625]
    assert na_logs[0].details['amount'] == pytest.approx(buffed_na)
    assert na_logs[1].details['amount'] == pytest.approx(base_na)
    exp_frames = [
        e.frame for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == CRESCENT_BUFF_KEY
    ]
    assert exp_frames == [600]


# ---------------------------------------------------------------------------
# 2. 宗室长弓 royalbow
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'crit_per_stack'), [(1, 8.0), (5, 16.0)])
def test_royal_bow_stacking_cap_and_crit_reset(refinement, crit_per_stack):
    party = [_member(AMBER, 'royalbow', refinement)]
    na_action = AMBER_DEF.action('normal_attack_1')
    base_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=na_action,
        hit_contexts=[HitContext(hit=True, critical=False)],
    )

    # 非暴击每次 +1 层（先将 icd 过期），至多 5 层
    cur = base_req
    for expected in (1, 2, 3, 4, 5, 5):
        res = calculate_action(cur)
        assert res.equipment_states[AMBER.character_id].effect('weapon:royalbow').stacks == expected
        nxt = apply_action_result(cur, res)
        st = nxt.equipment_states[AMBER.character_id].effect('weapon:royalbow').model_copy(update={'ready': True})
        cur = nxt.model_copy(
            update={
                'equipment_states': {
                    AMBER.character_id: nxt.equipment_states[AMBER.character_id].model_copy(
                        update={'effects': {'weapon:royalbow': st}}
                    )
                },
                'hit_contexts': [HitContext(hit=True, critical=False)],
            }
        )

    assert resolve_member_stats(cur, 0)['crit_rate'] == pytest.approx(0.05 + crit_per_stack * 5 / 100.0)

    # 暴击后立即清空层数
    crit_req = cur.model_copy(update={'hit_contexts': [HitContext(hit=True, critical=True)]})
    after_crit = apply_action_result(crit_req, calculate_action(crit_req))
    assert after_crit.equipment_states[AMBER.character_id].effect('weapon:royalbow').stacks == 0


def test_royal_bow_icd_18_frame_boundary_in_battle():
    instant_hit = ActionTiming(duration_frames=1.0, hit_frames=[0.0], snapshot_frame=0.0)
    party = [_battle_member(AMBER, 'royalbow', 1)]
    # 第 0 帧命中未暴击 -> 1 层 (icd 至第 18 帧)；第 17 帧命中不叠层；第 18 帧命中叠到 2 层
    battle = BattleRequest(
        party=party,
        damage_mode='sampled',
        seed=1,
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(actor=AMBER.character_id, action='normal_attack_1', timing=instant_hit),
                    Wait(frames=16),
                    ActionCommand(actor=AMBER.character_id, action='normal_attack_1', timing=instant_hit),
                    ActionCommand(actor=AMBER.character_id, action='normal_attack_1', timing=instant_hit),
                    Wait(frames=1),
                ]
            )
        ],
    )
    res = simulate_battle(battle)
    assert res.completed, res.error
    dmg_logs = [e for e in res.logs if e.kind == 'damage']
    # seed=2 下安柏 5% 基础暴击率三次均未暴击
    assert [e.details['critical'] for e in dmg_logs] == [False, False, False]
    assert res.final_state['equipment'][str(AMBER.character_id)]['effects']['weapon:royalbow']['stacks'] == 2


# ---------------------------------------------------------------------------
# 3. 弓藏 rust
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'normal_bonus'), [(1, 0.40), (5, 0.80)])
def test_rust_normal_charged_and_burst_damage(refinement, normal_bonus):
    rust_party = [_member(YOIMIYA, 'rust', refinement)]
    # 同基础攻击力与副属性的无被动弓作为基线对照
    base_party = [_member(YOIMIYA, 'royalbow', refinement)]

    # 1. 普攻：+40% / +80% 加算增伤
    base_na_req = ActionRequest(
        party=base_party,
        caster_index=0,
        active_index=0,
        action=YOIMIYA_DEF.action('normal_attack_1'),
    )
    rust_na_req = ActionRequest(
        party=rust_party,
        caster_index=0,
        active_index=0,
        action=YOIMIYA_DEF.action('normal_attack_1'),
    )
    base_na = calculate_action(base_na_req).damages[0].expected
    rust_na = calculate_action(rust_na_req).damages[0].expected
    base_phys_bonus = _total_dmg_bonus(base_na_req, 0, 'physical') / 100.0
    assert rust_na == pytest.approx(
        _expected_dmg_bonus_scaled_damage(base_na_req, base_na, base_phys_bonus, normal_bonus)
    )

    # 2. 重击：-10% 加算增伤
    base_ca_req = ActionRequest(
        party=base_party,
        caster_index=0,
        active_index=0,
        action=YOIMIYA_DEF.action('charged_attack'),
    )
    rust_ca_req = ActionRequest(
        party=rust_party,
        caster_index=0,
        active_index=0,
        action=YOIMIYA_DEF.action('charged_attack'),
    )
    base_ca = calculate_action(base_ca_req).damages[0].expected
    rust_ca = calculate_action(rust_ca_req).damages[0].expected
    base_pyro_bonus = _total_dmg_bonus(base_ca_req, 0, 'pyro') / 100.0
    assert rust_ca == pytest.approx(
        _expected_dmg_bonus_scaled_damage(base_ca_req, base_ca, base_pyro_bonus, -0.10)
    )

    # 3. 元素爆发：不受弓藏影响
    base_burst_req = ActionRequest(
        party=base_party,
        caster_index=0,
        active_index=0,
        action=YOIMIYA_DEF.action('burst'),
    )
    rust_burst_req = ActionRequest(
        party=rust_party,
        caster_index=0,
        active_index=0,
        action=YOIMIYA_DEF.action('burst'),
    )
    assert calculate_action(rust_burst_req).damages[0].expected == pytest.approx(
        calculate_action(base_burst_req).damages[0].expected
    )


# ---------------------------------------------------------------------------
# 4. 祭礼弓 sacrificialbow
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'expected_prob', 'expected_cd'), [(1, 0.4, 30.0), (5, 0.8, 16.0)])
def test_sacrificial_bow_explicit_reset_and_negative_cases(refinement, expected_prob, expected_cd):
    party = [_member(FISCHL, 'sacrificialbow', refinement), _member(ZHONGLI, 'blackcliffpole', 1)]

    # 正例：前台战技命中且 ready=True, proc=True
    ok_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=FISCHL_DEF.action('skill'),
        hit_contexts=[
            HitContext(
                hit=True,
                equipment_inputs={
                    FISCHL.character_id: {'weapon:sacrificialbow': SacrificialInputs(ready=True, proc=True)}
                },
            )
        ],
    )
    ok_res = calculate_action(ok_req)
    events = {e.key: e for e in ok_res.state_events}
    assert events['sacrificial.reset'].operation == 'activate'
    assert events['sacrificial.cooldown'].duration == pytest.approx(expected_cd)

    # always_proc=True 时无需显式 proc
    always_party = [_member(FISCHL, 'sacrificialbow', refinement, always_proc=True)]
    always_req = ActionRequest(
        party=always_party,
        caster_index=0,
        active_index=0,
        action=FISCHL_DEF.action('skill'),
        hit_contexts=[
            HitContext(
                hit=True,
                equipment_inputs={
                    FISCHL.character_id: {'weapon:sacrificialbow': SacrificialInputs(ready=True)}
                },
            )
        ],
    )
    always_res = calculate_action(always_req)
    assert any(e.key == 'sacrificial.reset' for e in always_res.state_events)
    assert resolve_weapon_properties(always_party[0].weapon)[3][0] / 100.0 == pytest.approx(expected_prob)

    # 反例 1：后台不触发
    off_req = ok_req.model_copy(update={'active_index': 1})
    assert not any(e.key == 'sacrificial.reset' for e in calculate_action(off_req).state_events)

    # 反例 2：冷却未就绪不触发
    not_ready_req = ok_req.model_copy(
        update={
            'hit_contexts': [
                HitContext(
                    hit=True,
                    equipment_inputs={
                        FISCHL.character_id: {'weapon:sacrificialbow': SacrificialInputs(ready=False, proc=True)}
                    },
                )
            ]
        }
    )
    assert not any(e.key == 'sacrificial.reset' for e in calculate_action(not_ready_req).state_events)

    # 反例 3：概率失败不触发
    fail_req = ok_req.model_copy(
        update={
            'hit_contexts': [
                HitContext(
                    hit=True,
                    equipment_inputs={
                        FISCHL.character_id: {'weapon:sacrificialbow': SacrificialInputs(ready=True, proc=False)}
                    },
                )
            ]
        }
    )
    assert not any(e.key == 'sacrificial.reset' for e in calculate_action(fail_req).state_events)


def test_sacrificial_bow_cooldown_960_frame_boundary_in_battle():
    # R5 祭礼弓 CD 为 16s (960 帧)，到期当帧仍在冷却（inclusive=True，同 gcsim StatusIsActive）：
    # 第 0 帧释放战技触发重置并进入 960 帧武器 CD；
    # 960 帧时 CD 未结束，第 2 次 E 施放后无法重置冷却（cooldown 停在 960 + 18 + 1500 = 2478）；
    # 961 帧时 CD 结束，第 2 次 E 施放后再次重置冷却（第 3 次 E 可立即施放）。
    instant_hit = ActionTiming(duration_frames=1.0, hit_frames=[0.0], snapshot_frame=0.0)
    party = [_battle_member(FISCHL, 'sacrificialbow', 5, always_proc=True)]
    res_early = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor=FISCHL.character_id, action='skill', timing=instant_hit),
                        Wait(frames=959),
                        ActionCommand(actor=FISCHL.character_id, action='skill', timing=instant_hit),
                    ]
                )
            ],
        )
    )
    assert res_early.completed, res_early.error
    # 960 帧第 2 次 E 未触发重置，战技进入完整冷却（960 + 18 + 1500 = 2478）
    assert res_early.final_state['cooldowns'][f'{FISCHL.character_id}.skill'] == 2478

    res_ready = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor=FISCHL.character_id, action='skill', timing=instant_hit),
                        Wait(frames=960),
                        ActionCommand(actor=FISCHL.character_id, action='skill', timing=instant_hit),
                        ActionCommand(actor=FISCHL.character_id, action='skill', timing=instant_hit),
                    ]
                )
            ],
        )
    )
    assert res_ready.completed, res_ready.error
    skill_starts = [
        e.frame for e in res_ready.logs
        if e.kind == 'action_start' and e.details.get('action') == 'skill'
    ]
    assert skill_starts == [0, 961, 962]


# ---------------------------------------------------------------------------
# 5. 暗巷猎手 alleyhunter
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'per_stack'), [(1, 2.0), (5, 4.0)])
def test_alley_hunter_stack_gain_decay_and_swap_invalidation(refinement, per_stack):
    # 开局钟离在前台、菲谢尔在后台：第 1 帧 +1 层，第 61 帧 +2 层 ... 第 541 帧满 10 层
    party = [_battle_member(ZHONGLI, 'blackcliffpole', 1), _battle_member(FISCHL, 'alleyhunter', refinement)]
    instant_hit = ActionTiming(duration_frames=1.0, hit_frames=[0.0], snapshot_frame=0.0)
    res_base = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[Rotation(steps=[Swap(actor=FISCHL.character_id, frames=0), ActionCommand(actor=FISCHL.character_id, action='normal_attack_1', timing=instant_hit)])],
        )
    )
    base_na = next(e.details['amount'] for e in res_base.logs if e.kind == 'damage')

    res_full = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[Rotation(steps=[Wait(frames=600), Swap(actor=FISCHL.character_id, frames=0), ActionCommand(actor=FISCHL.character_id, action='normal_attack_1', timing=instant_hit)])],
        )
    )
    assert res_full.completed, res_full.error
    assert res_full.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 10
    full_na = next(e.details['amount'] for e in res_full.logs if e.kind == 'damage')
    assert full_na == pytest.approx(base_na * (1.0 + per_stack * 10 / 100.0))

    # 边界测试：第 1 帧 1 层；第 60 帧仍 1 层；第 61 帧 2 层
    res_1 = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=[Wait(frames=1)])]))
    assert res_1.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 1
    res_60 = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=[Wait(frames=60)])]))
    assert res_60.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 1
    res_61 = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=[Wait(frames=61)])]))
    assert res_61.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 2

    # 切上场超过 4 秒 (240 帧) 开始每 60 帧 -2 层：
    # 第 600 帧 (满 10 层) 切菲谢尔上场 -> 第 839 帧仍 10 层，第 840 帧变为 8 层，第 900 帧变为 6 层
    res_decay_239 = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            rotations=[Rotation(steps=[Wait(frames=600), Swap(actor=FISCHL.character_id, frames=0), Wait(frames=239)])],
        )
    )
    assert res_decay_239.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 10

    res_decay_240 = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            rotations=[Rotation(steps=[Wait(frames=600), Swap(actor=FISCHL.character_id, frames=0), Wait(frames=240)])],
        )
    )
    assert res_decay_240.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 8

    res_decay_300 = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            rotations=[Rotation(steps=[Wait(frames=600), Swap(actor=FISCHL.character_id, frames=0), Wait(frames=300)])],
        )
    )
    assert res_decay_300.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 6

    # 切人使旧计时链失效：第 121 帧 (3 层) 切上场，停留 100 帧后再切回后台 -> 退场后 60 帧变为 4 层
    res_swap_cancel = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        Wait(frames=121),
                        Swap(actor=FISCHL.character_id, frames=0),
                        Wait(frames=100),
                        Swap(actor=ZHONGLI.character_id, frames=0),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    assert res_swap_cancel.final_state['equipment'][str(FISCHL.character_id)]['effects'][ALLEY_SOURCE]['stacks'] == 4


def test_alley_hunter_live_snapshot_for_off_field_oz():
    # 菲谢尔开局在场施放战技召唤奥兹后立刻切钟离上场，奥兹每次命中应实时读取后台逐渐增加的暗巷猎手层数
    party = [_battle_member(FISCHL, 'alleyhunter', 5), _battle_member(ZHONGLI, 'blackcliffpole', 1)]
    res = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor=FISCHL.character_id, action='skill'),
                        Swap(actor=ZHONGLI.character_id),
                        Wait(frames=240),
                    ]
                )
            ],
        )
    )
    assert res.completed, res.error
    oz_ticks = [
        e for e in res.logs
        if e.kind == 'damage' and e.details.get('action') == 'oz_tick'
    ]
    assert len(oz_ticks) == 4
    # 第 1 次奥兹 tick 时在后台未满 60 帧 (0 层)，随后每 59 帧一次依次吃到 1/2/3 层 (+4%/+8%/+12%)
    base_oz = oz_ticks[0].details['amount']
    for stacks, entry in enumerate(oz_ticks):
        assert entry.details['amount'] == pytest.approx(base_oz * (1.0 + 0.04 * stacks))
