"""P15 弓第四批 B + 法器第一批（悬黎千钧、柔风游弦、黑岩绯玉、昭心、万国诸海图谱）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Enemy,
    EquipmentState,
    HitContext,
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
    CYNO,
    FISCHL,
    MONA,
    QIQI,
    WANDERER,
    XINGQIU,
    YELAN,
    YOIMIYA,
    ZHONGLI,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.blackcliff.models import BlackcliffInputs
from gi_simulator.equipment.weapons.breezeborne_refrain.mechanics import expire_breezeborne_refrain
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.mappa_mare.mechanics import expire_mappa_mare
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild


def _member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=load_weapon(weapon_key, refinement=refinement),
    )


def _battle_member(identity, weapon_key, refinement=1, *, always_proc=False):
    return PartyMember(
        character=load_character(identity.key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement, always_proc=always_proc),
    )


def _dummy_skill(damage_type='normal', element=Element.NONE, *, reaction_damage=None):
    return Skill(
        name='测试命中',
        multiplier=100,
        element=element,
        damage_type=damage_type,
        reaction_damage=reaction_damage,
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
        ('jadevista', [64.0, 12.0], [128.0, 24.0]),
        ('breezebornerefrain', [20.0, 24.0], [40.0, 48.0]),
        ('blackcliffagate', [12.0], [24.0]),
        ('eyeofperception', [240.0, 12.0], [360.0, 8.0]),
        ('mappamare', [8.0], [16.0]),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    mechanisms = resolve(reg.mechanisms_loader)
    from gi_simulator.data.weapons import read_weapon_data

    record, *_ = read_weapon_data(key)
    assert validator(record['r1'], 1) == pytest.approx(r1_expected)
    assert validator(record['r5'], 5) == pytest.approx(r5_expected)

    summary = summary_builder(r1_expected)
    assert isinstance(summary, dict)

    expected_ids = {
        'jadevista': {'party_stats'},
        'breezebornerefrain': {'er', 'hymn', 'viper', 'expiry'},
        'blackcliffagate': {'attack', 'expiry'},
        'eyeofperception': {'orb'},
        'mappamare': {'stacks', 'expiry'},
    }[key]
    assert {mech['id'].removeprefix(f'weapon:{key}.') for mech in mechanisms} == expected_ids
    for mech in mechanisms:
        assert mech['id'].startswith(f'weapon:{key}.')
        assert callable(resolve(mech['implementation']))

    tampered = deepcopy(record['r1'])
    tampered['description'] = '已篡改描述'
    with pytest.raises(ValueError):
        validator(tampered, 1)


# ---------------------------------------------------------------------------
# 1. 悬黎千钧 jadevista
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'em_per_same', 'atk_per_diff'), [(1, 64.0, 0.12), (5, 128.0, 0.24)])
def test_jadevista_r1_r5_same_and_different_elements(refinement, em_per_same, atk_per_diff):
    # 单人队（0 队友）不触发任何加成
    solo_req = ActionRequest(
        action=_dummy_skill(),
        party=[_member(YELAN, 'jadevista', refinement=refinement)],
        caster_index=0,
    )
    solo_stats = resolve_member_stats(solo_req, 0)

    # 3 名异元素队友（无元素共鸣干扰）：夜兰（水）+ 宵宫（火）+ 菲谢尔（雷）+ 钟离（岩）
    diff_req = ActionRequest(
        action=_dummy_skill(),
        party=[
            _member(YELAN, 'jadevista', refinement=refinement),
            _member(YOIMIYA, 'thestringless', refinement=1),
            _member(FISCHL, 'thestringless', refinement=1),
            _member(ZHONGLI, 'favoniuslance', refinement=1),
        ],
        caster_index=0,
    )
    diff_stats = resolve_member_stats(diff_req, 0)
    base_atk = (
        solo_req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(solo_req.party[0].weapon)[1]
    )
    assert diff_stats['elemental_mastery'] == pytest.approx(solo_stats['elemental_mastery'])
    assert diff_stats['attack'] == pytest.approx(solo_stats['attack'] + base_atk * (3 * atk_per_diff))

    # 1 名同元素 + 2 名异元素队友：夜兰（水）+ 行秋（水）+ 宵宫（火）+ 钟离（岩）
    mixed_req = ActionRequest(
        action=_dummy_skill(),
        party=[
            _member(YELAN, 'jadevista', refinement=refinement),
            _member(XINGQIU, 'favoniussword', refinement=1),
            _member(YOIMIYA, 'thestringless', refinement=1),
            _member(ZHONGLI, 'favoniuslance', refinement=1),
        ],
        caster_index=0,
    )
    mixed_stats = resolve_member_stats(mixed_req, 0)
    assert mixed_stats['elemental_mastery'] == pytest.approx(solo_stats['elemental_mastery'] + em_per_same)
    assert mixed_stats['attack'] == pytest.approx(solo_stats['attack'] + base_atk * (2 * atk_per_diff))


def test_jadevista_same_element_priority_and_total_cap_three():
    # 4 人队：2 名同元素（行秋、莫娜）+ 1 名异元素（宵宫）-> 2 精通 + 1 攻击；3 名同元素 -> 3 精通 + 0 攻击
    solo_req = ActionRequest(
        action=_dummy_skill(),
        party=[_member(YELAN, 'jadevista', refinement=1)],
        caster_index=0,
    )
    solo_stats = resolve_member_stats(solo_req, 0)
    base_atk = (
        solo_req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(solo_req.party[0].weapon)[1]
    )
    mixed_req = ActionRequest(
        action=_dummy_skill(),
        party=[
            _member(YELAN, 'jadevista', refinement=1),
            _member(XINGQIU, 'favoniussword', refinement=1),
            _member(MONA, 'favoniuscodex', refinement=1),
            _member(YOIMIYA, 'thestringless', refinement=1),
        ],
        caster_index=0,
    )
    mixed_stats = resolve_member_stats(mixed_req, 0)
    assert mixed_stats['elemental_mastery'] == pytest.approx(solo_stats['elemental_mastery'] + 2 * 64.0)
    assert mixed_stats['attack'] == pytest.approx(solo_stats['attack'] + base_atk * 0.12)

    mono_req = ActionRequest(
        action=_dummy_skill(),
        party=[
            _member(YELAN, 'jadevista', refinement=1),
            _member(XINGQIU, 'favoniussword', refinement=1),
            _member(MONA, 'favoniuscodex', refinement=1),
            _member(BARBARA, 'favoniuscodex', refinement=1),
        ],
        caster_index=0,
    )
    mono_stats = resolve_member_stats(mono_req, 0)
    assert mono_stats['elemental_mastery'] == pytest.approx(solo_stats['elemental_mastery'] + 3 * 64.0)
    assert mono_stats['attack'] == pytest.approx(solo_stats['attack'])


# ---------------------------------------------------------------------------
# 2. 柔风游弦 breezebornerefrain
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'er_bonus', 'stellar_bonus'), [(1, 0.20, 24.0), (5, 0.40, 48.0)])
def test_breezebornerefrain_er_and_stacking_rules(refinement, er_bonus, stellar_bonus):
    holder_id = YELAN.character_id
    party = [
        _member(YELAN, 'breezebornerefrain', refinement=refinement),
        _member(CYNO, 'favoniuslance', refinement=1),
        _member(QIQI, 'favoniussword', refinement=1),
    ]
    req = ActionRequest(
        action=_dummy_skill(),
        party=party,
        caster_index=0,
        active_index=1,  # 装备者在后台也可触发
    )
    # 1) 常驻元素充能效率
    base_er_req = ActionRequest(
        action=_dummy_skill(),
        party=[_member(YELAN, 'thestringless', refinement=1)],
        caster_index=0,
    )
    assert resolve_member_stats(req, 0)['energy_recharge'] == pytest.approx(
        resolve_member_stats(base_er_req, 0)['energy_recharge'] + er_bonus
    )

    # 2) 反例：普攻、未命中、队友战技、直接星烁伤害均不叠层
    res_normal = calculate_action(req.model_copy(update={'action': _dummy_skill('normal')}))
    req = apply_action_result(req, res_normal)
    assert req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:breezebornerefrain').stacks == 0

    skill_action = _dummy_skill('skill', Element.HYDRO)
    req_miss = req.model_copy(update={'action': skill_action, 'hit_contexts': [HitContext(hit=False)]})
    req = apply_action_result(req, calculate_action(req_miss))
    assert req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:breezebornerefrain').stacks == 0

    req_teammate = req.model_copy(update={'caster_index': 1, 'action': _dummy_skill('skill', Element.ELECTRO)})
    req = apply_action_result(req, calculate_action(req_teammate))
    assert req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:breezebornerefrain').stacks == 0

    req_direct = req.model_copy(update={
        'action': _dummy_skill('skill', Element.ELECTRO, reaction_damage=Reaction.STELLAR_CONDUCT),
    })
    req = apply_action_result(req, calculate_action(req_direct))
    assert req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:breezebornerefrain').stacks == 0

    # 3) 正例：装备者在后台战技/爆发命中叠层，2 帧间隔内不重复叠层
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': skill_action})))
    assert req.equipment_states[holder_id].effect('weapon:breezebornerefrain').stacks == 1
    assert req.equipment_states[holder_id].effect('weapon:breezebornerefrain').icd_ready is False

    # 间隔内不叠层
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': skill_action})))
    assert req.equipment_states[holder_id].effect('weapon:breezebornerefrain').stacks == 1

    # 间隔结束后第 2、3 层触发「蛇信的死毒」
    req = expire_breezeborne_refrain(req, holder_id, window='icd')
    burst_action = _dummy_skill('burst', Element.HYDRO)
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': burst_action})))
    assert req.equipment_states[holder_id].effect('weapon:breezebornerefrain').stacks == 2

    req = expire_breezeborne_refrain(req, holder_id, window='icd')
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': skill_action})))
    state = req.equipment_states[holder_id].effect('weapon:breezebornerefrain')
    assert state.stacks == 0
    assert state.viper_active is True

    # 4) 死毒期间全队星烁反应伤害获得加成（以直接星超导伤害验证精确倍率）
    cyno_direct = _dummy_skill('skill', Element.ELECTRO, reaction_damage=Reaction.STELLAR_CONDUCT)
    cyno_req_with_viper = req.model_copy(update={'caster_index': 1, 'action': cyno_direct})
    dmg_with_viper = calculate_action(cyno_req_with_viper).damages[0].expected
    cyno_req_no_viper = expire_breezeborne_refrain(cyno_req_with_viper, holder_id, window='viper')
    dmg_no_viper = calculate_action(cyno_req_no_viper).damages[0].expected
    assert dmg_with_viper == pytest.approx(dmg_no_viper * (1 + stellar_bonus / 100))

    # 多名装备者不叠加
    two_holders_req = ActionRequest(
        action=cyno_direct,
        party=[
            _member(YELAN, 'breezebornerefrain', refinement=refinement),
            _member(CYNO, 'favoniuslance', refinement=1),
            _member(FISCHL, 'breezebornerefrain', refinement=1),
        ],
        caster_index=1,
        equipment_states={
            holder_id: req.equipment_states[holder_id].model_copy(deep=True),
            FISCHL.character_id: req.equipment_states[holder_id].model_copy(deep=True),
        },
    )
    dmg_two_holders = calculate_action(two_holders_req).damages[0].expected
    assert dmg_two_holders == pytest.approx(dmg_with_viper)


def test_breezebornerefrain_frame_boundaries():
    # 按帧验证：2 帧间隔（第 f+2 帧拦截、第 f+3 帧就绪）与 720 帧死毒（第 f+720 帧生效、第 f+721 帧失效）
    party = [
        _battle_member(FISCHL, 'breezebornerefrain', refinement=1),
        _battle_member(CYNO, 'favoniuslance', refinement=1),
    ]
    # 菲谢尔战技召唤奥兹后切后台，奥兹的战技协同攻击在后台叠满 3 层并触发死毒
    rot = Rotation(steps=[
        ActionCommand(action='skill'),
        Swap(actor='cyno'),
        Wait(frames=1000),
    ])
    res = simulate_battle(BattleRequest(
        party=party, rotations=[rot], damage_mode='expected', log_mode='full',
        enemy=Enemy(level=90),
    ))
    assert res.completed, res.error
    exp_frames = [
        e.frame for e in res.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'breezebornerefrain.viper'
    ]
    icd_exp_frames = [
        e.frame for e in res.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'breezebornerefrain.hymn_icd'
    ]
    assert len(icd_exp_frames) == 3
    assert len(exp_frames) == 1
    skill_hits = [e.frame for e in _damage_logs(res, actor=FISCHL.character_id)]
    assert icd_exp_frames[0] - skill_hits[0] == 3
    assert exp_frames[0] - skill_hits[2] == 721


# ---------------------------------------------------------------------------
# 3. 黑岩绯玉 blackcliffagate
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_per_stack'), [(1, 0.12), (5, 0.24)])
def test_blackcliffagate_r1_r5_stacks_and_non_triggers(refinement, atk_per_stack):
    holder_id = MONA.character_id
    req = ActionRequest(
        action=_dummy_skill('normal', Element.HYDRO),
        party=[_member(MONA, 'blackcliffagate', refinement=refinement), _member(BENNETT, 'favoniussword', refinement=1)],
        caster_index=0,
    )
    base_atk = (
        req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(req.party[0].weapon)[1]
    )
    before_atk = resolve_member_stats(req, 0)['attack']

    # 反例：未击败敌人不叠层；后台击败不叠层
    req = apply_action_result(req, calculate_action(req))
    assert sum(req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:blackcliffagate').slots) == 0

    defeated_inputs = {holder_id: {'weapon:blackcliffagate': BlackcliffInputs(enemy_defeated=True)}}
    res_off_field = calculate_action(req.model_copy(update={'active_index': 1, 'equipment_inputs': defeated_inputs}))
    req = apply_action_result(req, res_off_field)
    assert sum(req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:blackcliffagate').slots) == 0

    # 正例：在场击败最多叠 3 层
    for expected_stacks in (1, 2, 3, 3):
        res_hit = calculate_action(req.model_copy(update={'equipment_inputs': defeated_inputs}))
        req = apply_action_result(req, res_hit)
        assert sum(req.equipment_states[holder_id].effect('weapon:blackcliffagate').slots) == expected_stacks

    after_atk = resolve_member_stats(req, 0)['attack']
    assert after_atk == pytest.approx(before_atk + base_atk * (3 * atk_per_stack))


# ---------------------------------------------------------------------------
# 4. 昭心 eyeofperception
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'orb_mult', 'cd_seconds'), [(1, 240.0, 12), (5, 360.0, 8)])
def test_eyeofperception_r1_r5_orb_and_cooldown_boundary(refinement, orb_mult, cd_seconds):
    party = [
        _battle_member(WANDERER, 'eyeofperception', refinement=refinement, always_proc=True),
        _battle_member(XINGQIU, 'favoniussword', refinement=1),
    ]
    rot = Rotation(steps=[
        ActionCommand(action='burst'),
        Wait(frames=80),
        ActionCommand(action='normal_attack_1'),
        Wait(frames=cd_seconds * 60 - 1),  # 仍在冷却边界内再打一次普攻，不应触发
        ActionCommand(action='normal_attack_1'),
        Wait(frames=30),
        ActionCommand(action='normal_attack_1'),  # 冷却已过，应再次触发
        Wait(frames=30),
    ])
    res = simulate_battle(BattleRequest(
        party=party, rotations=[rot], damage_mode='expected', log_mode='full',
        enemy=Enemy(level=90),
    ))
    assert res.completed, res.error
    orb_logs = _damage_logs(res, actor=WANDERER.character_id, skill_contains='昭心·回响')
    assert len(orb_logs) == 2

    req = ActionRequest(
        action=Skill(name='昭心·回响', multiplier=orb_mult, element=Element.NONE),
        party=party,
        caster_index=0,
        enemy=Enemy(level=90),
    )
    expected_orb_dmg = calculate_action(req).damages[0].expected
    assert orb_logs[0].details['expected'] == pytest.approx(expected_orb_dmg)
    assert orb_logs[0].details['element'] == 'none'


def test_eyeofperception_snapshot_and_probability():
    # 1) 触发时锁面板（讨龙 48% 攻击力在第 600 帧后过期，第 595 帧命中普攻发射的法球在第 605 帧命中仍吃满 48% 攻击力）
    party = [
        _battle_member(WANDERER, 'eyeofperception', refinement=1, always_proc=True),
        _battle_member(BARBARA, 'thrillingtalesofdragonslayers', refinement=5),
    ]
    orb_skill = Skill(name='昭心·回响', multiplier=240, element=Element.NONE)
    base_orb = calculate_action(ActionRequest(
        action=orb_skill, party=party, caster_index=0, enemy=Enemy(level=90),
    )).damages[0].expected
    base_atk = (
        party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(party[0].weapon)[1]
    )
    total_atk = resolve_member_stats(ActionRequest(
        action=orb_skill, party=party, caster_index=0, enemy=Enemy(level=90),
    ), 0)['attack']
    expected_buffed_orb = base_orb * ((total_atk + base_atk * 0.48) / total_atk)

    res_snap = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            Swap(actor='barbara'),
            Swap(actor='wanderer'),  # 触发讨龙 600 帧（10 秒）48% 攻击力
            Wait(frames=580),
            ActionCommand(action='normal_attack_1'),  # 在讨龙到期前触发昭心，10 帧延迟后讨龙已过期
            Wait(frames=40),
        ])],
        damage_mode='expected', log_mode='full', enemy=Enemy(level=90),
    ))
    assert res_snap.completed, res_snap.error
    snap_orbs = _damage_logs(res_snap, actor=WANDERER.character_id, skill_contains='昭心·回响')
    assert len(snap_orbs) == 1
    assert snap_orbs[0].details['expected'] == pytest.approx(expected_buffed_orb)
    assert snap_orbs[0].details['expected'] != pytest.approx(base_orb)

    # 2) 50% 概率判定：多种子下既有触发也有未触发
    proc_counts = []
    for seed in range(12):
        res_rng = simulate_battle(BattleRequest(
            party=[_battle_member(WANDERER, 'eyeofperception', refinement=1, always_proc=False)],
            rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=20)])],
            seed=seed, damage_mode='expected', log_mode='full', enemy=Enemy(level=90),
        ))
        proc_counts.append(len(_damage_logs(res_rng, actor=WANDERER.character_id, skill_contains='昭心·回响')))
    assert 0 in proc_counts and 1 in proc_counts


# ---------------------------------------------------------------------------
# 5. 万国诸海图谱 mappamare
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'per_stack'), [(1, 8.0), (5, 16.0)])
def test_mappamare_r1_r5_reactions_off_field_and_expiry(refinement, per_stack):
    holder_id = WANDERER.character_id
    anemo_skill = _dummy_skill('normal', Element.ANEMO)
    phys_skill = _dummy_skill('normal', Element.NONE)
    req = ActionRequest(
        action=anemo_skill,
        party=[_member(WANDERER, 'mappamare', refinement=refinement), _member(BARBARA, 'favoniuscodex', refinement=1)],
        caster_index=0,
        active_index=0,
    )
    base_res = calculate_action(req).damages[0]
    base_anemo = base_res.expected
    base_phys = calculate_action(req.model_copy(update={'action': phys_skill})).damages[0].expected
    anemo_dmg_mult = base_res.breakdown.damage_bonus_multiplier

    # 反例 1：后台触发反应不叠层
    off_req = req.model_copy(update={'active_index': 1})
    off_req = apply_action_result(off_req, record_combat_events(
        off_req, [ReactionEvent(source_id=holder_id, reaction=Reaction.SWIRL, elements=['anemo', 'hydro'])],
    ))
    assert off_req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:mappamare').stacks == 0

    # 反例 2：燃烧持续伤害 (ongoing=True) 不叠层
    req = apply_action_result(req, record_combat_events(
        req, [ReactionEvent(source_id=holder_id, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True)],
    ))
    assert req.equipment_states.get(holder_id, EquipmentState()).effect('weapon:mappamare').stacks == 0

    # 正例：在场触发扩散与超绽放，最多叠 2 层（火水冰雷风岩草增伤，不含物理）
    req = apply_action_result(req, record_combat_events(
        req, [ReactionEvent(source_id=holder_id, reaction=Reaction.SWIRL, elements=['anemo', 'hydro'])],
    ))
    assert req.equipment_states[holder_id].effect('weapon:mappamare').stacks == 1
    anemo_1 = calculate_action(req).damages[0].expected
    assert anemo_1 == pytest.approx(base_anemo * ((anemo_dmg_mult + per_stack / 100) / anemo_dmg_mult))

    req = apply_action_result(req, record_combat_events(
        req, [ReactionEvent(source_id=holder_id, reaction=Reaction.HYPERBLOOM, elements=['electro', 'hydro', 'dendro'])],
    ))
    assert req.equipment_states[holder_id].effect('weapon:mappamare').stacks == 2

    # 第 3 次反应仍保持 2 层
    req = apply_action_result(req, record_combat_events(
        req, [ReactionEvent(source_id=holder_id, reaction=Reaction.SWIRL, elements=['anemo', 'pyro'])],
    ))
    assert req.equipment_states[holder_id].effect('weapon:mappamare').stacks == 2

    anemo_2 = calculate_action(req).damages[0].expected
    phys_2 = calculate_action(req.model_copy(update={'action': phys_skill})).damages[0].expected
    assert anemo_2 == pytest.approx(base_anemo * ((anemo_dmg_mult + 2 * per_stack / 100) / anemo_dmg_mult))
    assert phys_2 == pytest.approx(base_phys)

    # 到期后清零
    req = expire_mappa_mare(req, holder_id)
    assert req.equipment_states[holder_id].effect('weapon:mappamare').stacks == 0
    assert calculate_action(req).damages[0].expected == pytest.approx(base_anemo)


def test_mappamare_600_frame_boundary():
    # 按帧战斗验证：第 f+600 帧仍生效，第 f+601 帧失效
    party = [
        _battle_member(BARBARA, 'mappamare', refinement=1),
        _battle_member(FISCHL, 'thestringless', refinement=1),
    ]
    rot = Rotation(steps=[
        Swap(actor='fischl'),
        ActionCommand(action='skill'),  # 挂雷
        Wait(frames=30),
        Swap(actor='barbara'),
        ActionCommand(action='normal_attack_1'),  # 触发感电获得第 1 层
        Wait(frames=620),
    ])
    res = simulate_battle(BattleRequest(
        party=party, rotations=[rot], damage_mode='expected', log_mode='full',
        enemy=Enemy(level=90),
    ))
    assert res.completed, res.error
    react_frames = [
        e.frame for e in res.logs
        if e.kind == 'reaction_event' and e.details.get('event', {}).get('source_id') == BARBARA.character_id
    ]
    exp_frames = [
        e.frame for e in res.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'mappamare.buff'
    ]
    assert exp_frames == [react_frames[-1] + 601]
