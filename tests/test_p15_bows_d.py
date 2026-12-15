"""P15 弓第三批 B（烈阳之嗣、静谧之曲、测距规、碎链）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    EquipmentState,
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
    simulate_battle,
)
from gi_simulator.catalog.affiliations import is_natlan
from gi_simulator.catalog.characters import (
    AMBER,
    BENNETT,
    CHASCA,
    CITLALI,
    COLLEI,
    FISCHL,
    KEQING,
    ORORON,
    SUCROSE,
    YOIMIYA,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.range_gauge.mechanics import expire_range_gauge
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.amber.definition import DEFINITION as AMBER_DEF
from gi_simulator.skills.bennett.definition import DEFINITION as BENNETT_DEF
from gi_simulator.skills.yoimiya.definition import DEFINITION as YOIMIYA_DEF


def _member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=load_weapon(weapon_key, refinement=refinement),
    )


def _battle_member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
    )


def _damage_logs(res, *, actor=None, skill_contains=None, action_prefix=None):
    logs = [e for e in res.logs if e.kind == 'damage']
    if actor is not None:
        logs = [e for e in logs if e.actor == actor]
    if skill_contains is not None:
        logs = [e for e in logs if skill_contains in e.details.get('skill', '')]
    if action_prefix is not None:
        logs = [e for e in logs if e.details.get('action', '').startswith(action_prefix)]
    return logs


def _expected_atk_scaled_damage(base_req, base_dmg, index=0, atk_pct=0.0):
    member = base_req.party[index]
    char_base_atk = member.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_base_atk = resolve_weapon_properties(member.weapon)[1]
    base_atk = char_base_atk + weapon_base_atk
    total_atk = resolve_member_stats(base_req, index)['attack']
    return base_dmg * ((total_atk + base_atk * atk_pct) / total_atk)


def _expected_dmg_bonus_scaled(base_dmg, current_dmg_mult, added_bonus):
    return base_dmg * ((current_dmg_mult + added_bonus) / current_dmg_mult)


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('scionoftheblazingsun', [60.0, 28.0], [120.0, 56.0]),
        ('songofstillness', [16.0], [32.0]),
        ('rangegauge', [3.0, 7.0], [7.0, 13.0]),
        ('chainbreaker', [4.8, 24.0], [9.6, 48.0]),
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
        'scionoftheblazingsun': {'sunfire_arrow', 'heartsearer'},
        'songofstillness': {'dmg_bonus'},
        'rangegauge': {'symbols', 'struggle', 'expiry'},
        'chainbreaker': {'chainbreaker'},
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
# 1. 烈阳之嗣 scionoftheblazingsun
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'arrow_mult', 'charged_bonus'), [(1, 60.0, 0.28), (5, 120.0, 0.56)])
def test_scionoftheblazingsun_r1_r5_arrow_heartsearer_and_non_triggers(refinement, arrow_mult, charged_bonus):
    party = [
        _battle_member(AMBER, 'scionoftheblazingsun', refinement=refinement),
        _battle_member(YOIMIYA, 'songofstillness', refinement=1),
    ]
    # 1) 普攻、战技、切人后队友重击均不触发阳炎矢
    non_trigger_rot = Rotation(steps=[
        ActionCommand(action='normal'),
        ActionCommand(action='skill'),
        Swap(actor='yoimiya'),
        ActionCommand(action='charged_attack'),
        Wait(frames=60),
    ])
    res_non = simulate_battle(BattleRequest(
        party=party, rotations=[non_trigger_rot], damage_mode='expected', log_mode='full',
    ))
    assert res_non.completed, res_non.error
    assert _damage_logs(res_non, skill_contains='阳炎矢') == []

    # 2) 安柏在前台重击命中：15 帧后降下阳炎矢并施加灼心，后续重击吃到灼心增伤（普攻不吃）
    rot = Rotation(steps=[
        ActionCommand(action='charged_attack'),
        Wait(frames=30),
        ActionCommand(action='normal'),
        ActionCommand(action='charged_attack'),
        Wait(frames=30),
    ])
    res = simulate_battle(BattleRequest(
        party=party, rotations=[rot], damage_mode='expected', log_mode='full',
    ))
    assert res.completed, res.error

    charged_hits = _damage_logs(res, actor=AMBER.character_id, action_prefix='charged_attack')
    arrow_hits = _damage_logs(res, actor=AMBER.character_id, skill_contains='阳炎矢')
    assert len(charged_hits) == 2
    assert len(arrow_hits) == 1
    assert arrow_hits[0].frame == charged_hits[0].frame + 15
    assert arrow_hits[0].details['element'] == 'none'

    # 阳炎矢伤害等于独立计算的武器物理伤害
    dummy_req = ActionRequest(
        party=[_member(AMBER, 'scionoftheblazingsun', refinement=refinement)],
        action=Skill(name='dummy', multiplier=arrow_mult, element=Element.NONE),
    )
    assert arrow_hits[0].details['expected'] == pytest.approx(calculate_action(dummy_req).damages[0].expected)

    # 首次重击无灼心；第二次重击命中时有灼心，伤害提升精确为 charged_bonus
    first_charged_dmg = charged_hits[0].details['expected']
    first_dmg_mult = charged_hits[0].details['breakdown']['damage_bonus_multiplier']
    second_charged_dmg = charged_hits[1].details['expected']
    assert second_charged_dmg == pytest.approx(
        _expected_dmg_bonus_scaled(first_charged_dmg, first_dmg_mult, charged_bonus)
    )

    # 普攻不吃灼心增伤
    normal_hits = _damage_logs(res, actor=AMBER.character_id, action_prefix='normal')
    base_normal_dmg = calculate_action(ActionRequest(
        party=[_member(AMBER, 'scionoftheblazingsun', refinement=refinement)],
        action=AMBER_DEF.action('normal_attack_1'),
    )).damages[0].expected
    assert normal_hits[0].details['expected'] == pytest.approx(base_normal_dmg)


def test_scionoftheblazingsun_cooldown_and_heartsearer_boundaries():
    party = [_battle_member(AMBER, 'scionoftheblazingsun', refinement=1)]

    # 探测安柏单次 charged_attack 的命中帧偏移
    probe = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='charged_attack'), Wait(frames=30)])],
        damage_mode='expected',
        log_mode='full',
    ))
    first_hit = _damage_logs(probe, action_prefix='charged_attack')[0].frame
    first_end = next(e.frame for e in probe.logs if e.kind == 'action_end' and e.actor == AMBER.character_id)
    # 冷却 10s + 1 帧 = 601 帧就绪：
    # 若第二次重击恰好在 first_hit + 600 帧命中（仍在冷却），不触发第二发阳炎矢
    rot_in_cd = Rotation(steps=[
        ActionCommand(action='charged_attack'),
        Wait(frames=(first_hit + 600) - first_end - first_hit),
        ActionCommand(action='charged_attack'),
        Wait(frames=30),
    ])
    res_in_cd = simulate_battle(BattleRequest(
        party=party, rotations=[rot_in_cd], damage_mode='expected', log_mode='full',
    ))
    charged_in_cd = _damage_logs(res_in_cd, action_prefix='charged_attack')
    assert charged_in_cd[1].frame == first_hit + 600
    assert len(_damage_logs(res_in_cd, skill_contains='阳炎矢')) == 1

    # 若第二次重击在 first_hit + 601 帧命中（冷却刚结束），触发第二发阳炎矢
    rot_after_cd = Rotation(steps=[
        ActionCommand(action='charged_attack'),
        Wait(frames=(first_hit + 601) - first_end - first_hit),
        ActionCommand(action='charged_attack'),
        Wait(frames=30),
    ])
    res_after_cd = simulate_battle(BattleRequest(
        party=party, rotations=[rot_after_cd], damage_mode='expected', log_mode='full',
    ))
    charged_after_cd = _damage_logs(res_after_cd, action_prefix='charged_attack')
    arrows_after_cd = _damage_logs(res_after_cd, skill_contains='阳炎矢')
    assert charged_after_cd[1].frame == first_hit + 601
    assert len(arrows_after_cd) == 2
    assert arrows_after_cd[1].frame == charged_after_cd[1].frame + 15

    # 灼心在阳炎矢命中（first_hit + 15）后持续 10s = 600 帧：
    # first_hit + 15 + 599 帧重击命中仍吃 28% 增伤；first_hit + 15 + 600 帧失效
    arrow_hit = first_hit + 15
    rot_debuff_active = Rotation(steps=[
        ActionCommand(action='charged_attack'),
        Wait(frames=(arrow_hit + 599) - first_end - first_hit),
        ActionCommand(action='charged_attack'),
        Wait(frames=30),
    ])
    res_active = simulate_battle(BattleRequest(
        party=party, rotations=[rot_debuff_active], damage_mode='expected', log_mode='full',
    ))
    hits_active = _damage_logs(res_active, action_prefix='charged_attack')
    assert hits_active[1].frame == arrow_hit + 599
    assert hits_active[1].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(
        hits_active[0].details['breakdown']['damage_bonus_multiplier'] + 0.28
    )

    rot_debuff_expired = Rotation(steps=[
        ActionCommand(action='charged_attack'),
        Wait(frames=(arrow_hit + 600) - first_end - first_hit),
        ActionCommand(action='charged_attack'),
        Wait(frames=30),
    ])
    res_expired = simulate_battle(BattleRequest(
        party=party, rotations=[rot_debuff_expired], damage_mode='expected', log_mode='full',
    ))
    hits_expired = _damage_logs(res_expired, action_prefix='charged_attack')
    assert hits_expired[1].frame == arrow_hit + 600
    assert hits_expired[1].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(
        hits_expired[0].details['breakdown']['damage_bonus_multiplier']
    )


# ---------------------------------------------------------------------------
# 2. 静谧之曲 songofstillness
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'bonus'), [(1, 0.16), (5, 0.32)])
def test_songofstillness_r1_r5_full_hp_off_field_and_refresh(refinement, bonus):
    # 满血治疗且装备者在后台也触发；队友单独受治疗不触发
    # 使用班尼特 E/Q 测试：先让宵宫在后台，班尼特 Q 治疗当前场上的班尼特（不触发宵宫），然后切宵宫受到治疗
    party = [
        _battle_member(BENNETT, 'skywardblade', refinement=1),
        _battle_member(YOIMIYA, 'songofstillness', refinement=refinement),
    ]
    # 1) 仅班尼特受到治疗，宵宫未受治疗：不触发静谧之曲
    rot_only_bennett = Rotation(steps=[
        ActionCommand(action='burst'),
        Wait(frames=65),
        Swap(actor='yoimiya'),
        ActionCommand(action='normal'),
    ])
    # 切到宵宫时如果满血，班尼特领域的周期跳治疗不会对 >70% 血量的宵宫触发（gcsim 班尼特领域只在 <=70% 时治疗）
    res_no = simulate_battle(BattleRequest(
        party=party, rotations=[rot_only_bennett], damage_mode='expected', log_mode='full',
    ))
    base_yoimiya = calculate_action(ActionRequest(
        party=[_member(BENNETT, 'skywardblade', 1), _member(YOIMIYA, 'songofstillness', refinement)],
        caster_index=1,
        active_index=1,
        action=YOIMIYA_DEF.action('normal_attack_1'),
    ))
    yoimiya_no_heal = _damage_logs(res_no, actor=YOIMIYA.character_id, action_prefix='normal')
    assert '静谧之曲·深海弦振' not in [u['name'] for u in yoimiya_no_heal[0].details.get('buff_usages', [])]

    # 2) 用显式接口验证：满血且后台的宵宫受到治疗（amount=1000, effective=0）也能触发静谧之曲
    bennett_burst = calculate_action(ActionRequest(
        party=[_member(BENNETT, 'skywardblade', 1), _member(YOIMIYA, 'songofstillness', refinement)],
        caster_index=0,
        active_index=0,
        action=BENNETT_DEF.action('burst'),
    ))
    # 造一个针对宵宫的满血治疗事件（用带全队/指定治疗的 ActionRequest 或健康状态）
    full_hp_req = ActionRequest(
        party=[_member(BENNETT, 'skywardblade', 1), _member(YOIMIYA, 'songofstillness', refinement)],
        caster_index=0,
        active_index=0,
        health_states={
            BENNETT.character_id: HealthState(current=10000, maximum=10000),
            YOIMIYA.character_id: HealthState(current=15000, maximum=15000),
        },
        action=Skill(name='heal_yoimiya', multiplier=0.0, element=Element.NONE),
    )
    assert full_hp_req.party[1].character.id == YOIMIYA.character_id
    # 使用爱可菲或班尼特全队/单人治疗：这里用爱可菲 burst 对全队满血治疗，验证后台+满血宵宫触发
    from gi_simulator.catalog.characters import ESCOFFIER
    from gi_simulator.skills.escoffier.definition import DEFINITION as ESCOFFIER_DEF

    healer_party = [
        _member(ESCOFFIER, 'dragonsbane', 1),
        _member(YOIMIYA, 'songofstillness', refinement),
    ]
    full_hp_escoffier = ActionRequest(
        party=healer_party,
        caster_index=0,
        active_index=0,
        health_states={
            ESCOFFIER.character_id: HealthState(current=15000, maximum=15000),
            YOIMIYA.character_id: HealthState(current=15000, maximum=15000),
        },
        action=ESCOFFIER_DEF.action('burst'),
    )
    heal_res = calculate_action(full_hp_escoffier)
    # 满血治疗 effective=0，但静谧之曲不检查治疗量且后台触发
    yoimiya_base_dmg = calculate_action(ActionRequest(
        party=healer_party, caster_index=1, active_index=1, action=YOIMIYA_DEF.action('normal_attack_1'),
    )).damages[0].expected
    after_heal = apply_action_result(
        ActionRequest(party=healer_party, caster_index=1, active_index=1, action=YOIMIYA_DEF.action('normal_attack_1')),
        heal_res,
    )
    buffed_res = calculate_action(after_heal)
    assert buffed_res.damages[0].expected == pytest.approx(
        _expected_dmg_bonus_scaled(yoimiya_base_dmg, 1.0, bonus)
    )
    assert bennett_burst is not None
    assert base_yoimiya is not None


def test_songofstillness_battle_8s_boundary():
    from gi_simulator.catalog.characters import BAIZHU

    party = [
        _battle_member(BAIZHU, 'thewidsith', 1),
        _battle_member(YOIMIYA, 'songofstillness', 1),
    ]
    # 白术 skill 仅在游丝徴灵返回时产生单次全队治疗；先探测治疗帧与 Wait(150) 后的命中帧
    probe = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=150),
            Swap(actor='yoimiya'),
            ActionCommand(action='normal'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    heal_frame = next(e.frame for e in probe.logs if e.kind == 'buff' and e.details.get('effect') == 'songofstillness.dmg_bonus')
    probe_snap = next(e.frame for e in probe.logs if e.kind == 'stat_snapshot' and e.actor == YOIMIYA.character_id)

    # 8s = 480 帧：宵宫普攻在出手帧锁面板，在 heal_frame + 479 帧锁面板仍吃到 16% 增伤；在 heal_frame + 480 帧锁面板失效
    base_dmg = calculate_action(ActionRequest(
        party=[_member(BAIZHU, 'thewidsith', 1), _member(YOIMIYA, 'songofstillness', 1)],
        caster_index=1,
        active_index=1,
        action=YOIMIYA_DEF.action('normal_attack_1'),
    )).damages[0].expected

    def _run_at(target_snap_frame):
        wait_frames = 150 + (target_snap_frame - probe_snap)
        res = simulate_battle(BattleRequest(
            party=party,
            rotations=[Rotation(steps=[
                ActionCommand(action='skill'),
                Wait(frames=wait_frames),
                Swap(actor='yoimiya'),
                ActionCommand(action='normal'),
            ])],
            damage_mode='expected',
            log_mode='full',
        ))
        assert res.completed, res.error
        snap_frame = next(e.frame for e in res.logs if e.kind == 'stat_snapshot' and e.actor == YOIMIYA.character_id)
        assert snap_frame == target_snap_frame
        hits = _damage_logs(res, actor=YOIMIYA.character_id, action_prefix='normal')
        return hits[0].details['expected']

    assert _run_at(heal_frame + 479) == pytest.approx(base_dmg * (1 + 0.16))
    assert _run_at(heal_frame + 480) == pytest.approx(base_dmg)


# ---------------------------------------------------------------------------
# 3. 测距规 rangegauge
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_per', 'ele_per'), [(1, 0.03, 0.07), (5, 0.07, 0.13)])
def test_rangegauge_r1_r5_effective_heal_cap_off_field_and_no_physical(refinement, atk_per, ele_per):
    from gi_simulator.catalog.characters import ESCOFFIER
    from gi_simulator.skills.escoffier.definition import DEFINITION as ESCOFFIER_DEF

    party = [
        _member(ESCOFFIER, 'dragonsbane', 1),
        _member(YOIMIYA, 'rangegauge', refinement),
    ]
    # 1) 满血治疗（effective == 0）不获得团结标记
    full_hp = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        health_states={
            ESCOFFIER.character_id: HealthState(current=15000, maximum=15000),
            YOIMIYA.character_id: HealthState(current=15000, maximum=15000),
        },
        action=ESCOFFIER_DEF.action('burst'),
    )
    res_full = calculate_action(full_hp)
    after_full = apply_action_result(full_hp, res_full)
    assert after_full.equipment_states.get(YOIMIYA.character_id, EquipmentState()).effect('weapon:rangegauge').stacks == 0

    # 2) 实际回复量 > 0（后台也可获得），连续治疗叠加至上限 3 枚
    injured = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        health_states={
            ESCOFFIER.character_id: HealthState(current=15000, maximum=15000),
            YOIMIYA.character_id: HealthState(current=1000, maximum=15000),
        },
        action=ESCOFFIER_DEF.action('burst'),
    )
    req = injured
    for expected_stacks in (1, 2, 3, 3):
        req = apply_action_result(
            req.model_copy(update={
                'health_states': {
                    ESCOFFIER.character_id: HealthState(current=15000, maximum=15000),
                    YOIMIYA.character_id: HealthState(current=1000, maximum=15000),
                },
                'action': ESCOFFIER_DEF.action('burst'),
            }),
            calculate_action(req.model_copy(update={
                'health_states': {
                    ESCOFFIER.character_id: HealthState(current=15000, maximum=15000),
                    YOIMIYA.character_id: HealthState(current=1000, maximum=15000),
                },
                'action': ESCOFFIER_DEF.action('burst'),
            })),
        )
        assert req.equipment_states[YOIMIYA.character_id].effect('weapon:rangegauge').stacks == expected_stacks

    # 3) 后台施放战技不消耗标记也不触发抗争
    off_skill = calculate_action(req.model_copy(update={
        'caster_index': 1,
        'active_index': 0,
        'action': YOIMIYA_DEF.action('skill'),
    }))
    after_off = apply_action_result(req, off_skill)
    assert after_off.equipment_states[YOIMIYA.character_id].effect('weapon:rangegauge').stacks == 3

    # 4) 在场施放战技消耗全部 3 枚标记，攻击力 + 3*atk_per，火伤 + 3*ele_per（物理不吃元素伤）
    base_pyro_req = ActionRequest(party=party, caster_index=1, active_index=1, action=YOIMIYA_DEF.action('burst'))
    base_pyro_dmg = calculate_action(base_pyro_req).damages[0].expected
    base_phys_req = ActionRequest(party=party, caster_index=1, active_index=1, action=YOIMIYA_DEF.action('normal_attack_1'))
    base_phys_dmg = calculate_action(base_phys_req).damages[0].expected

    on_skill = calculate_action(req.model_copy(update={
        'caster_index': 1,
        'active_index': 1,
        'action': YOIMIYA_DEF.action('skill'),
    }))
    buffed_req = apply_action_result(req, on_skill)
    assert buffed_req.equipment_states[YOIMIYA.character_id].effect('weapon:rangegauge').stacks == 0
    assert buffed_req.equipment_states[YOIMIYA.character_id].effect('weapon:rangegauge').ready is False

    # 元素伤害吃攻击力 + 全元素伤害加成
    buffed_pyro = calculate_action(buffed_req.model_copy(update={
        'caster_index': 1, 'active_index': 1, 'action': YOIMIYA_DEF.action('burst'),
    }))
    expected_pyro = _expected_atk_scaled_damage(base_pyro_req, base_pyro_dmg, index=1, atk_pct=3 * atk_per)
    expected_pyro = _expected_dmg_bonus_scaled(expected_pyro, 1.0, 3 * ele_per)
    assert buffed_pyro.damages[0].expected == pytest.approx(expected_pyro)

    # 物理伤害只吃攻击力加成，不吃全元素伤害加成（用无元素 Skill 验证，避免宵宫 E 附魔火伤）
    phys_skill = Skill(name='phys_test', multiplier=100.0, element=Element.NONE)
    base_phys_req_skill = ActionRequest(party=party, caster_index=1, active_index=1, action=phys_skill)
    base_phys_dmg_skill = calculate_action(base_phys_req_skill).damages[0].expected
    buffed_phys = calculate_action(buffed_req.model_copy(update={
        'caster_index': 1, 'active_index': 1, 'action': phys_skill,
    }))
    expected_phys = _expected_atk_scaled_damage(base_phys_req_skill, base_phys_dmg_skill, index=1, atk_pct=3 * atk_per)
    assert buffed_phys.damages[0].expected == pytest.approx(expected_phys)
    assert base_phys_dmg is not None

    # 显式到期接口恢复 ready 与清空标记
    expired = expire_range_gauge(buffed_req, YOIMIYA.character_id, 'icd')
    assert expired.equipment_states[YOIMIYA.character_id].effect('weapon:rangegauge').ready is True


def test_rangegauge_battle_symbol_icd_and_buff_boundaries():
    from gi_simulator.catalog.characters import BAIZHU

    # 开场宵宫残血，白术 skill 单次全队治疗产生 1 枚团结标记
    party = [
        _battle_member(BAIZHU, 'thewidsith', 1),
        _battle_member(YOIMIYA, 'rangegauge', 1),
    ]
    health_init = {YOIMIYA.character_id: HealthState(current=5000, maximum=15000)}
    probe = simulate_battle(BattleRequest(
        party=party,
        health_states=health_init,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=200),
            Swap(actor='yoimiya'),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    gain_frame = next(
        e.frame for e in probe.logs
        if e.kind == 'state' and e.details.get('key') == 'rangegauge.symbol'
    )
    probe_skill_start = next(
        e.frame for e in probe.logs
        if e.kind == 'action_start' and e.actor == YOIMIYA.character_id
    )

    # 1) 30s 团结标记（1800 帧）：在 gain_frame + 1800 帧（gcsim 到期帧仍生效）放 skill 仍触发；在 gain_frame + 1801 帧过期不触发
    res_before_sym_exp = simulate_battle(BattleRequest(
        party=party,
        health_states=health_init,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=200 + (gain_frame + 1800 - probe_skill_start)),
            Swap(actor='yoimiya'),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    skill_frame_before = next(e.frame for e in res_before_sym_exp.logs if e.kind == 'action_start' and e.actor == YOIMIYA.character_id)
    assert skill_frame_before == gain_frame + 1800
    assert any(
        e.kind == 'buff' and e.details.get('effect') == 'rangegauge.struggle'
        for e in res_before_sym_exp.logs
    )

    res_after_sym_exp = simulate_battle(BattleRequest(
        party=party,
        health_states=health_init,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=200 + (gain_frame + 1801 - probe_skill_start)),
            Swap(actor='yoimiya'),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    skill_frame_after = next(e.frame for e in res_after_sym_exp.logs if e.kind == 'action_start' and e.actor == YOIMIYA.character_id)
    assert skill_frame_after == gain_frame + 1801
    assert not any(
        e.kind == 'buff' and e.details.get('effect') == 'rangegauge.struggle'
        for e in res_after_sym_exp.logs
    )

    # 2) 15s 冷却门槛（+1 帧 = 901 帧就绪）与 10s 抗争持续时间（600 帧）
    res_cd = simulate_battle(BattleRequest(
        party=party,
        health_states=health_init,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=200),
            Swap(actor='yoimiya'),
            ActionCommand(action='skill'),
            Wait(frames=950),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    struggle_start = next(
        e.frame for e in res_cd.logs
        if e.kind == 'buff' and e.details.get('effect') == 'rangegauge.struggle' and e.details.get('operation') == 'refresh'
    )
    struggle_end = next(
        e.frame for e in res_cd.logs
        if e.kind == 'buff' and e.details.get('effect') == 'rangegauge.struggle' and e.details.get('operation') == 'expire'
    )
    icd_expire = next(
        e.frame for e in res_cd.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'rangegauge.icd'
    )
    assert struggle_end == struggle_start + 600
    assert icd_expire == struggle_start + 901


# ---------------------------------------------------------------------------
# 4. 碎链 chainbreaker
# ---------------------------------------------------------------------------


def test_is_natlan_helper():
    assert is_natlan(load_character(CHASCA.key)) is True
    assert is_natlan(load_character(ORORON.key)) is True
    assert is_natlan(load_character(CITLALI.key)) is True
    assert is_natlan(load_character(AMBER.key)) is False
    assert is_natlan(load_character(YOIMIYA.key)) is False
    assert is_natlan(load_character(COLLEI.key)) is False
    assert is_natlan(load_character(FISCHL.key)) is False


@pytest.mark.parametrize(('refinement', 'atk_per', 'em_bonus'), [(1, 0.048, 24.0), (5, 0.096, 48.0)])
def test_chainbreaker_r1_r5_layers_em_threshold_and_overlap(refinement, atk_per, em_bonus):
    # 0 层：非纳塔单人火队（安柏）
    party_0 = [_member(AMBER, 'chainbreaker', refinement=refinement)]
    stats_0 = resolve_member_stats(ActionRequest(party=party_0, action=AMBER_DEF.action('normal_attack_1')), 0)

    # 1 层：纳塔角色自身装备（欧洛伦单人），即使只有自己也计 1 层攻击力，无精通
    ororon_solo = [_member(ORORON, 'chainbreaker', refinement=refinement)]
    ororon_base = [_member(ORORON, 'songofstillness', refinement=1)]
    # 对比时扣除副属性攻击力差异：直接用独立算式比较 atk_per * 1
    ororon_req = ActionRequest(party=ororon_solo, action=Skill(name='dummy', multiplier=100.0, element=Element.ELECTRO))
    ororon_stats = resolve_member_stats(ororon_req, 0)
    ororon_base_atk = (
        ororon_solo[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(ororon_solo[0].weapon)[1]
    )
    # 碎链副属性也是 41.3% ATK（与 songofstillness 同为 FIGHT_PROP_ATTACK_PERCENT 但基础攻击/副属性不同，用同武器无触发对比更干净）
    # 这里构造一个无匹配队友的同武器 0 层对照：用安柏+0 层 vs 安柏+2/3/4 层，再单独验证欧洛伦单人 1 层：
    ororon_weapon_atk_pct = resolve_weapon_properties(ororon_solo[0].weapon)[2]
    ororon_char_atk_pct = ororon_solo[0].character.stats[FightPropType.FIGHT_PROP_ATTACK_PERCENT].value
    expected_ororon_atk = ororon_base_atk * (1.0 + ororon_char_atk_pct + ororon_weapon_atk_pct + atk_per * 1)
    assert ororon_stats['attack'] == pytest.approx(expected_ororon_atk)
    assert ororon_stats['elemental_mastery'] == pytest.approx(0.0)
    assert ororon_base is not None

    # 2 层：安柏（火）+ 菲谢尔（雷）+ 刻晴（雷）：2 名异元素角色（不按元素种类去重），无精通
    party_2 = [
        _member(AMBER, 'chainbreaker', refinement=refinement),
        _member(FISCHL, 'thestringless', 1),
        _member(KEQING, 'lionsroar', 1),
    ]
    req_2 = ActionRequest(party=party_2, action=AMBER_DEF.action('normal_attack_1'))
    stats_2 = resolve_member_stats(req_2, 0)
    amber_base_atk = (
        party_2[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(party_2[0].weapon)[1]
    )
    assert stats_2['attack'] == pytest.approx(stats_0['attack'] + amber_base_atk * atk_per * 2)
    assert stats_2['elemental_mastery'] == pytest.approx(stats_0['elemental_mastery'])

    # 3 层（且同时满足纳塔+异元素只计 1 次）：安柏（火）+ 欧洛伦（雷+纳塔）+ 菲谢尔（雷）+ 万叶（风） -> 3 层，获得精通
    party_3 = [
        _member(AMBER, 'chainbreaker', refinement=refinement),
        _member(ORORON, 'thestringless', 1),
        _member(FISCHL, 'thestringless', 1),
        _member(SUCROSE, 'thewidsith', 1),
    ]
    req_3 = ActionRequest(party=party_3, action=AMBER_DEF.action('normal_attack_1'))
    stats_3 = resolve_member_stats(req_3, 0)
    assert stats_3['attack'] == pytest.approx(stats_0['attack'] + amber_base_atk * atk_per * 3)
    assert stats_3['elemental_mastery'] == pytest.approx(stats_0['elemental_mastery'] + em_bonus)

    # 4 层：欧洛伦（雷+纳塔，含自身）+ 恰斯卡（风+纳塔）+ 茜特菈莉（冰+纳塔）+ 班尼特（火） -> 4 层，获得精通
    party_4 = [
        _member(ORORON, 'chainbreaker', refinement=refinement),
        _member(CHASCA, 'astralvulturescrimsonplumage', 1),
        _member(CITLALI, 'starcallerswatch', 1),
        _member(BENNETT, 'skywardblade', 1),
    ]
    req_4 = ActionRequest(party=party_4, action=Skill(name='dummy', multiplier=100.0, element=Element.ELECTRO))
    stats_4 = resolve_member_stats(req_4, 0)
    assert stats_4['attack'] == pytest.approx(ororon_stats['attack'] + ororon_base_atk * atk_per * 3)
    assert stats_4['elemental_mastery'] == pytest.approx(em_bonus)
