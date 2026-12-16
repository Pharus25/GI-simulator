"""P17 三星武器 B（信使、神射手之誓、弹弓、鸦羽弓、魔导绪论、翡玉法球）单元测试与按帧战斗验证。"""
import copy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Enemy,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties, weapon_stats
from gi_simulator.equipment.weapons.emerald_orb.definition import (
    MECHANISMS as EMERALD_MECHANISMS,
    passive_summary as emerald_summary,
)
from gi_simulator.equipment.weapons.emerald_orb.mechanics import expire_emerald_orb
from gi_simulator.equipment.weapons.emerald_orb.validation import validate_passive as validate_emerald
from gi_simulator.equipment.weapons.lions_roar.definition import (
    MAGICGUIDE_MECHANISMS,
    RAVENBOW_MECHANISMS,
    passive_summary as lions_roar_summary,
)
from gi_simulator.equipment.weapons.lions_roar.validation import (
    validate_magicguide_passive,
    validate_ravenbow_passive,
)
from gi_simulator.equipment.weapons.messenger.definition import (
    MECHANISMS as MESSENGER_MECHANISMS,
    passive_summary as messenger_summary,
)
from gi_simulator.equipment.weapons.messenger.mechanics import messenger_proc_damage
from gi_simulator.equipment.weapons.messenger.models import MessengerInputs
from gi_simulator.equipment.weapons.messenger.validation import validate_passive as validate_messenger
from gi_simulator.equipment.weapons.sharpshooters_oath.definition import (
    MECHANISMS as SHARPSHOOTER_MECHANISMS,
    passive_summary as sharpshooter_summary,
)
from gi_simulator.equipment.weapons.sharpshooters_oath.models import SharpshootersOathInputs
from gi_simulator.equipment.weapons.sharpshooters_oath.validation import validate_passive as validate_sharpshooter
from gi_simulator.equipment.weapons.slingshot.definition import (
    MECHANISMS as SLINGSHOT_MECHANISMS,
    passive_summary as slingshot_summary,
)
from gi_simulator.equipment.weapons.slingshot.models import SlingshotInputs
from gi_simulator.equipment.weapons.slingshot.validation import validate_passive as validate_slingshot
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import Reaction
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.amber import actions as amber_actions
from gi_simulator.skills.chasca import actions as chasca_actions
from gi_simulator.skills.ganyu import actions as ganyu_actions
from gi_simulator.skills.tartaglia import actions as tartaglia_actions


def _member(char_key, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement),
    )


def _action_request(
    party, *, action, caster_index=0, active_index=0, hit=True,
    enemy_auras=None, equipment_inputs=None, hit_equipment_inputs=None,
):
    hit_contexts = None
    if enemy_auras is not None or hit_equipment_inputs is not None:
        hit_contexts = [HitContext(
            hit=hit,
            enemy_auras=list(enemy_auras) if enemy_auras is not None else None,
            equipment_inputs=hit_equipment_inputs or {},
        )]
    return ActionRequest(
        party=party,
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        hit=hit,
        enemy=Enemy(level=90),
        hit_contexts=hit_contexts,
        equipment_inputs=equipment_inputs or {},
    )


def _damage_math(base_dmg, dmg_bonus_pct, *, crit_damage=0.0, enemy_level=90, char_level=90, res=0.10):
    def_mult = (char_level + 100) / ((char_level + 100) + (enemy_level + 100))
    return base_dmg * (1 + dmg_bonus_pct / 100) * (1 + crit_damage) * def_mult * (1 - res)


def _base_attack(member):
    return (
        fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
        + weapon_stats(member.character, member.weapon)['base_attack']
    )


# --- 1. 参数、描述校验与机制注册 ---


def test_r1_to_r5_parameters_validation_and_mechanisms():
    messenger = [resolve_weapon_properties(WeaponBuild(key='messenger', refinement=r))[3] for r in range(1, 6)]
    assert messenger == [[100.0], [125.0], [150.0], [175.0], [200.0]]
    assert messenger_summary(messenger[0]) == {'damage_from_attack': 100.0, 'cooldown': 10}

    sharpshooter = [
        resolve_weapon_properties(WeaponBuild(key='sharpshootersoath', refinement=r))[3] for r in range(1, 6)
    ]
    assert sharpshooter == [[24.0], [30.0], [36.0], [42.0], [48.0]]
    assert sharpshooter_summary(sharpshooter[0]) == {'damage_bonus': 24.0}

    slingshot = [resolve_weapon_properties(WeaponBuild(key='slingshot', refinement=r))[3] for r in range(1, 6)]
    assert slingshot == [[36.0], [42.0], [48.0], [54.0], [60.0]]
    assert slingshot_summary(slingshot[0]) == {
        'damage_bonus': 36.0,
        'timeout_penalty': -10.0,
        'fast_travel_limit_frames': 18,
    }

    ravenbow = [resolve_weapon_properties(WeaponBuild(key='ravenbow', refinement=r))[3] for r in range(1, 6)]
    assert ravenbow == [[12.0], [15.0], [18.0], [21.0], [24.0]]
    assert lions_roar_summary(ravenbow[0]) == {'damage_bonus': 12.0}

    magicguide = [resolve_weapon_properties(WeaponBuild(key='magicguide', refinement=r))[3] for r in range(1, 6)]
    assert magicguide == [[12.0], [15.0], [18.0], [21.0], [24.0]]
    assert lions_roar_summary(magicguide[0]) == {'damage_bonus': 12.0}

    emerald = [resolve_weapon_properties(WeaponBuild(key='emeraldorb', refinement=r))[3] for r in range(1, 6)]
    assert emerald == [[20.0], [25.0], [30.0], [35.0], [40.0]]
    assert emerald_summary(emerald[0]) == {'attack_percent': 20.0, 'duration': 12}

    validators = [
        ('messenger', validate_messenger, MESSENGER_MECHANISMS),
        ('sharpshootersoath', validate_sharpshooter, SHARPSHOOTER_MECHANISMS),
        ('slingshot', validate_slingshot, SLINGSHOT_MECHANISMS),
        ('ravenbow', validate_ravenbow_passive, RAVENBOW_MECHANISMS),
        ('magicguide', validate_magicguide_passive, MAGICGUIDE_MECHANISMS),
        ('emeraldorb', validate_emerald, EMERALD_MECHANISMS),
    ]
    for key, validator, mechanisms in validators:
        read_weapon_data(key)
        reg = equipment_registration(f'weapon:{key}')
        assert reg.key == key
        assert mechanisms
        for mech in mechanisms:
            assert callable(resolve(mech['implementation']))
        with pytest.raises(ValueError):
            validator({'description': '描述已篡改', 'values': ['10%']}, 1)
        with pytest.raises(ValueError):
            validator({'description': 'bad', 'values': ['10%', '20%']}, 1)


# --- 2. 信使 (messenger) ---


def test_messenger_trigger_conditions_and_guaranteed_crit():
    amber_r1 = _member('amber', 'messenger', refinement=1)
    amber_r5 = _member('amber', 'messenger', refinement=5)
    source = 'weapon:messenger'

    # 正例：在场重击命中要害且冷却就绪 -> 产生 10 秒冷却事件
    req = _action_request(
        [amber_r1],
        action=amber_actions.aimed_shot(level=10),
        hit_equipment_inputs={amber_r1.character.id: {source: MessengerInputs(weak_point_hit=True, ready=True)}},
    )
    res = calculate_action(req)
    assert len(res.state_events) == 1
    assert res.state_events[0].key == 'messenger.cooldown'
    assert res.state_events[0].duration == 10

    # 反例：非重击（普通攻击）不触发、冷却中不触发、未命中要害不触发、后台不触发、miss 不触发
    normal_res = calculate_action(_action_request(
        [amber_r1],
        action=amber_actions.normal_attack_1(level=10),
        hit_equipment_inputs={amber_r1.character.id: {source: MessengerInputs(weak_point_hit=True, ready=True)}},
    ))
    assert normal_res.state_events == []

    cd_res = calculate_action(_action_request(
        [amber_r1],
        action=amber_actions.aimed_shot(level=10),
        hit_equipment_inputs={amber_r1.character.id: {source: MessengerInputs(weak_point_hit=True, ready=False)}},
    ))
    assert cd_res.state_events == []

    no_weakspot_res = calculate_action(_action_request(
        [amber_r1],
        action=amber_actions.aimed_shot(level=10),
        hit_equipment_inputs={amber_r1.character.id: {source: MessengerInputs(weak_point_hit=False, ready=True)}},
    ))
    assert no_weakspot_res.state_events == []

    off_field_res = calculate_action(_action_request(
        [amber_r1, _member('kaeya', 'coolsteel')],
        action=amber_actions.aimed_shot(level=10),
        caster_index=0,
        active_index=1,
        hit_equipment_inputs={amber_r1.character.id: {source: MessengerInputs(weak_point_hit=True, ready=True)}},
    ))
    assert off_field_res.state_events == []

    miss_res = calculate_action(_action_request(
        [amber_r1],
        action=amber_actions.aimed_shot(level=10),
        hit=False,
        hit_equipment_inputs={amber_r1.character.id: {source: MessengerInputs(weak_point_hit=True, ready=True)}},
    ))
    assert miss_res.state_events == []

    # expected 模式下信使额外伤害等于暴击伤害（R1=100% 攻击力，R5=200% 攻击力）
    for member, mult in ((amber_r1, 1.0), (amber_r5, 2.0)):
        proc_skill = messenger_proc_damage(member.weapon)
        proc_req = _action_request([member], action=proc_skill)
        stats = resolve_member_stats(proc_req, 0)
        proc_res = calculate_action(proc_req)
        dmg = proc_res.damages[0]
        expected_crit = _damage_math(stats['attack'] * mult, 0.0, crit_damage=stats['crit_damage'])
        assert dmg.effective_crit_rate == pytest.approx(1.0)
        assert dmg.critical == pytest.approx(expected_crit)
        assert dmg.expected == pytest.approx(expected_crit)


def test_messenger_battle_cooldown_boundary_and_sampled_crit():
    amber = _member('amber', 'messenger', refinement=1)

    # 多个随机种子下的 sampled 模式：信使被动伤害段均必定暴击
    for seed in (1, 7, 42, 99, 2025):
        battle = simulate_battle(BattleRequest(
            party=[amber],
            enemy=Enemy(level=90),
            rotations=[Rotation(steps=[
                ActionCommand(actor=amber.character.id, action='charged_attack[hold=0,weakspot=1]'),
                Wait(frames=30),
            ])],
            damage_mode='sampled',
            seed=seed,
            log_mode='full',
        ))
        assert battle.completed, battle.error
        proc_hits = [e for e in battle.logs if e.kind == 'damage' and e.details.get('action') == '信使·飞矢传书']
        assert len(proc_hits) == 1
        assert proc_hits[0].details['critical'] is True

    # 10 秒（600 帧）冷却边界：
    # charged_attack[hold=0] hit_frames=[25]，第 0 帧施放 -> 第 25 帧命中触发冷却；
    # 1 帧后（第 26 帧）信使伤害命中；
    # 冷却 gate 为 25 + 601 = 626：第 625 帧命中仍在冷却中（第 600 帧刚从触发起算），第 626 帧命中才重新触发。
    # 命中偏移为 25 帧：第 600 帧施放 -> 第 625 帧命中（不触发）；第 601 帧施放 -> 第 626 帧命中（触发）。
    battle_early = simulate_battle(BattleRequest(
        party=[amber],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor=amber.character.id, action='charged_attack[hold=0,weakspot=1]'),
            Wait(frames=600 - 25),  # 25 帧动作结束后等到第 600 帧
            ActionCommand(actor=amber.character.id, action='charged_attack[hold=0,weakspot=1]'),
            Wait(frames=10),
        ])],
        log_mode='full',
    ))
    assert battle_early.completed, battle_early.error
    assert len([e for e in battle_early.logs if e.kind == 'damage' and e.details.get('action') == '信使·飞矢传书']) == 1

    battle_ready = simulate_battle(BattleRequest(
        party=[amber],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor=amber.character.id, action='charged_attack[hold=0,weakspot=1]'),
            Wait(frames=601 - 25),  # 等到第 601 帧施放，第 626 帧命中
            ActionCommand(actor=amber.character.id, action='charged_attack[hold=0,weakspot=1]'),
            Wait(frames=10),
        ])],
        log_mode='full',
    ))
    assert battle_ready.completed, battle_ready.error
    proc_hits = [e for e in battle_ready.logs if e.kind == 'damage' and e.details.get('action') == '信使·飞矢传书']
    assert len(proc_hits) == 2
    assert proc_hits[0].frame == 26
    assert proc_hits[1].frame == 627



def test_messenger_snapshots_before_the_hits_own_callbacks():
    # gcsim 在 OnEnemyDamage 里立即锁面板，早于本段攻击回调：触发信使的那一箭带出的安柏突破四
    # （要害命中后攻击力 +15%）不计入这次信使伤害。
    amber = _member('amber', 'messenger', refinement=1)
    stats = resolve_member_stats(ActionRequest(
        party=[amber], action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    battle = simulate_battle(BattleRequest(
        party=[amber],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor=amber.character.id, action='charged_attack[hold=0,weakspot=1]'),
            Wait(frames=30),
        ])],
        log_mode='full',
    ))
    assert battle.completed, battle.error
    proc = next(e for e in battle.logs if e.kind == 'damage' and e.details.get('action') == '信使·飞矢传书')
    assert proc.details['expected'] == pytest.approx(
        _damage_math(stats['attack'] * 1.0, 0.0, crit_damage=stats['crit_damage']))

# --- 3. 神射手之誓 (sharpshootersoath) ---


def test_sharpshooters_oath_weak_point_and_off_field():
    amber_r1 = _member('amber', 'sharpshootersoath', refinement=1)
    amber_r5 = _member('amber', 'sharpshootersoath', refinement=5)
    kaeya = _member('kaeya', 'coolsteel')

    for member, bonus in ((amber_r1, 24.0), (amber_r5, 48.0)):
        # 正例：命中要害（且不限伤害类型与在场，后台战技命中要害同样生效）
        req_hit = _action_request(
            [member, kaeya],
            action=amber_actions.bunny_explode(level=10),
            caster_index=0,
            active_index=1,
            hit_equipment_inputs={member.character.id: {'weapon:sharpshootersoath': SharpshootersOathInputs(weak_point_hit=True)}},
        )
        res_hit = calculate_action(req_hit)
        stats = resolve_member_stats(req_hit, 0)
        skill = amber_actions.bunny_explode(level=10)
        expected = _damage_math(stats['attack'] * skill.multiplier, bonus)
        assert res_hit.damages[0].non_critical == pytest.approx(expected)

        # 反例：未命中要害
        req_no = _action_request([member], action=amber_actions.bunny_explode(level=10))
        res_no = calculate_action(req_no)
        expected_no = _damage_math(stats['attack'] * skill.multiplier, 0.0)
        assert res_no.damages[0].non_critical == pytest.approx(expected_no)

    # 按帧战斗：weakspot=1 生效，无 weakspot 不生效
    battle = simulate_battle(BattleRequest(
        party=[amber_r1],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor=amber_r1.character.id, action='charged_attack[hold=0,weakspot=1]'),
            ActionCommand(actor=amber_r1.character.id, action='charged_attack[hold=0]'),
        ])],
        log_mode='full',
    ))
    assert battle.completed, battle.error
    dmg_logs = [e for e in battle.logs if e.kind == 'damage']
    assert len(dmg_logs) == 2
    assert '神射手之誓·精准' in [b['name'] for b in dmg_logs[0].details['buff_usages']]
    assert '神射手之誓·精准' not in [b['name'] for b in dmg_logs[1].details['buff_usages']]


# --- 4. 弹弓 (slingshot) ---


def test_slingshot_travel_threshold_fallback_and_exceptions():
    amber_r1 = _member('amber', 'slingshot', refinement=1)
    amber_r5 = _member('amber', 'slingshot', refinement=5)
    source = 'weapon:slingshot'

    # 边界：18 帧内（含 18）增伤，超过 18 帧（19 帧）减伤 10%（不随精炼变化）
    for member, fast_bonus in ((amber_r1, 36.0), (amber_r5, 60.0)):
        skill = amber_actions.normal_attack_1(level=10)
        req_18 = _action_request(
            [member],
            action=skill,
            hit_equipment_inputs={member.character.id: {source: SlingshotInputs(travel_frames=18)}},
        )
        stats = resolve_member_stats(req_18, 0)
        res_18 = calculate_action(req_18)
        assert res_18.damages[0].non_critical == pytest.approx(
            _damage_math(stats['attack'] * skill.multiplier, fast_bonus)
        )

        req_19 = _action_request(
            [member],
            action=skill,
            hit_equipment_inputs={member.character.id: {source: SlingshotInputs(travel_frames=19)}},
        )
        res_19 = calculate_action(req_19)
        assert res_19.damages[0].non_critical == pytest.approx(
            _damage_math(stats['attack'] * skill.multiplier, -10.0)
        )

    # 非普攻重击（战技）不受影响
    skill_e = amber_actions.bunny_explode(level=10)
    res_e = calculate_action(_action_request([amber_r1], action=skill_e))
    stats_e = resolve_member_stats(_action_request([amber_r1], action=skill_e), 0)
    assert res_e.damages[0].non_critical == pytest.approx(
        _damage_math(stats_e['attack'] * skill_e.multiplier, 0.0)
    )

    # 单次计算无帧信息时使用 amos_bow 的飞行时间表：甘雨霜华绽放默认 28 帧 -> 减伤 10%
    ganyu = _member('ganyu', 'slingshot', refinement=1)
    bloom_skill = ganyu_actions.damage('frostflake_bloom', level=10)
    req_bloom = _action_request([ganyu], action=bloom_skill)
    stats_g = resolve_member_stats(req_bloom, 0)
    res_bloom = calculate_action(req_bloom)
    assert res_bloom.damages[0].non_critical == pytest.approx(
        _damage_math(stats_g['attack'] * bloom_skill.multiplier, -10.0)
    )

    # 例外 1：达达利亚近战形态普攻/重击不受影响
    tartaglia = _member('tartaglia', 'slingshot', refinement=1)
    melee_skill = tartaglia_actions.damage('melee_normal_attack_1', level=10)
    req_melee = _action_request(
        [tartaglia],
        action=melee_skill,
        hit_equipment_inputs={tartaglia.character.id: {source: SlingshotInputs(travel_frames=5)}},
    )
    stats_t = resolve_member_stats(req_melee, 0)
    res_melee = calculate_action(req_melee)
    assert res_melee.damages[0].non_critical == pytest.approx(
        _damage_math(stats_t['attack'] * melee_skill.multiplier, 28.8)
    )

    # 例外 2：恰斯卡带夜魂标签的普攻/重击不受影响
    chasca = _member('chasca', 'slingshot', refinement=1)
    ns_skill = chasca_actions.damage('shadowhunt_shell', level=10)
    req_ns = _action_request(
        [chasca],
        action=ns_skill,
        hit_equipment_inputs={chasca.character.id: {source: SlingshotInputs(travel_frames=5)}},
    )
    stats_c = resolve_member_stats(req_ns, 0)
    res_ns = calculate_action(req_ns)
    assert res_ns.damages[0].non_critical == pytest.approx(
        _damage_math(stats_c['attack'] * ns_skill.multiplier, 0.0)
    )

    # 按帧战斗：安柏 aimed_shot (travel=10 <= 18) 增伤，charged_attack[hold=1,travel=30] (>18) 减伤 10%
    battle = simulate_battle(BattleRequest(
        party=[amber_r1],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor=amber_r1.character.id, action='aimed_shot'),
            ActionCommand(actor=amber_r1.character.id, action='charged_attack[hold=1,travel=30]'),
            Wait(frames=30),
        ])],
        log_mode='full',
    ))
    assert battle.completed, battle.error
    dmg_logs = [e for e in battle.logs if e.kind == 'damage']
    assert len(dmg_logs) == 2
    assert '弹弓·近距增伤' in [b['name'] for b in dmg_logs[0].details['buff_usages']]
    assert '弹弓·超时减伤' in [b['name'] for b in dmg_logs[1].details['buff_usages']]


# --- 5. 鸦羽弓 (ravenbow) & 魔导绪论 (magicguide) ---


def test_ravenbow_and_magicguide_aura_conditions():
    amber_r1 = _member('amber', 'ravenbow', refinement=1)
    amber_r5 = _member('amber', 'ravenbow', refinement=5)

    for member, bonus in ((amber_r1, 12.0), (amber_r5, 24.0)):
        skill = amber_actions.bunny_explode(level=10)
        stats = resolve_member_stats(_action_request([member], action=skill), 0)
        for aura in ('hydro', 'pyro', 'burning'):
            res = calculate_action(_action_request([member], action=skill, enemy_auras=[aura]))
            assert res.damages[0].non_critical == pytest.approx(
                _damage_math(stats['attack'] * skill.multiplier, bonus)
            )
        for aura in ('cryo', 'electro', 'dendro'):
            res = calculate_action(_action_request([member], action=skill, enemy_auras=[aura]))
            assert res.damages[0].non_critical == pytest.approx(
                _damage_math(stats['attack'] * skill.multiplier, 0.0)
            )

    lisa_r1 = _member('lisa', 'magicguide', refinement=1)
    lisa_r5 = _member('lisa', 'magicguide', refinement=5)
    lisa_skill = Skill(name='n', multiplier=100.0, element=Element.ELECTRO, damage_type='normal')
    for member, bonus in ((lisa_r1, 12.0), (lisa_r5, 24.0)):
        stats = resolve_member_stats(_action_request([member], action=lisa_skill), 0)
        for aura in ('hydro', 'electro'):
            res = calculate_action(_action_request([member], action=lisa_skill, enemy_auras=[aura]))
            assert res.damages[0].non_critical == pytest.approx(
                _damage_math(stats['attack'] * 1.0, bonus)
            )
        # 按本地描述：冰/冻结/火不触发魔导绪论
        for aura in ('cryo', 'frozen', 'pyro'):
            res = calculate_action(_action_request([member], action=lisa_skill, enemy_auras=[aura]))
            assert res.damages[0].non_critical == pytest.approx(
                _damage_math(stats['attack'] * 1.0, 0.0)
            )


# --- 6. 翡玉法球 (emeraldorb) ---


def test_emerald_orb_reactions_refinement_and_expiry():
    mona_r1 = _member('mona', 'emeraldorb', refinement=1)
    mona_r5 = _member('mona', 'emeraldorb', refinement=5)
    amber = _member('amber', 'ravenbow')

    base_req = _action_request([mona_r1, amber], action=Skill(name='t', multiplier=100, element=Element.NONE))
    base_atk_r1 = resolve_member_stats(base_req, 0)['attack']
    base_atk_r5 = resolve_member_stats(
        _action_request([mona_r5], action=Skill(name='t', multiplier=100, element=Element.NONE)), 0
    )['attack']
    raw_base_atk_r1 = _base_attack(mona_r1)
    raw_base_atk_r5 = _base_attack(mona_r5)

    # 各种触发反应（含蒸发、感电、月感电、冰冻、绽放、月绽放、水扩散）
    trigger_events = [
        ReactionEvent(reaction=Reaction.VAPORIZE, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.PYRO]),
        ReactionEvent(reaction=Reaction.ELECTRO_CHARGED, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.ELECTRO]),
        ReactionEvent(reaction=Reaction.LUNAR_CHARGED, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.ELECTRO]),
        ReactionEvent(reaction=Reaction.FREEZE, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.CRYO]),
        ReactionEvent(reaction=Reaction.BLOOM, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.DENDRO]),
        ReactionEvent(reaction=Reaction.LUNAR_BLOOM, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.DENDRO]),
        ReactionEvent(reaction=Reaction.SWIRL, source_id=mona_r1.character.id, elements=[Element.ANEMO, Element.HYDRO]),
    ]
    for ev in trigger_events:
        req = copy.deepcopy(base_req)
        after = apply_action_result(req, record_combat_events(req, [ev]))
        atk_after = resolve_member_stats(after, 0)['attack']
        assert atk_after == pytest.approx(base_atk_r1 + raw_base_atk_r1 * 0.20)
        # 到期接口清除
        expired = expire_emerald_orb(after, mona_r1.character.id)
        assert resolve_member_stats(expired, 0)['attack'] == pytest.approx(base_atk_r1)

    # R5 数值为 +40% 攻击力
    req_r5 = _action_request([mona_r5], action=Skill(name='t', multiplier=100, element=Element.NONE))
    after_r5 = apply_action_result(
        req_r5,
        record_combat_events(req_r5, [ReactionEvent(
            reaction=Reaction.VAPORIZE, source_id=mona_r5.character.id, elements=[Element.PYRO, Element.HYDRO],
        )]),
    )
    assert resolve_member_stats(after_r5, 0)['attack'] == pytest.approx(base_atk_r5 + raw_base_atk_r5 * 0.40)

    # 反例：后台不触发、非触发反应（火扩散/超载）不触发、队友触发不触发
    off_field_req = _action_request(
        [mona_r1, amber], action=Skill(name='t', multiplier=100, element=Element.NONE), active_index=1,
    )
    off_field_after = apply_action_result(
        off_field_req,
        record_combat_events(off_field_req, [ReactionEvent(
            reaction=Reaction.VAPORIZE, source_id=mona_r1.character.id, elements=[Element.HYDRO, Element.PYRO],
        )]),
    )
    assert resolve_member_stats(off_field_after, 0)['attack'] == pytest.approx(base_atk_r1)

    wrong_reactions = [
        ReactionEvent(reaction=Reaction.OVERLOADED, source_id=mona_r1.character.id, elements=[Element.PYRO, Element.ELECTRO]),
        ReactionEvent(reaction=Reaction.SWIRL, source_id=mona_r1.character.id, elements=[Element.ANEMO, Element.PYRO]),
        ReactionEvent(reaction=Reaction.VAPORIZE, source_id=amber.character.id, elements=[Element.PYRO, Element.HYDRO]),
    ]
    for ev in wrong_reactions:
        req = copy.deepcopy(base_req)
        after = apply_action_result(req, record_combat_events(req, [ev]))
        assert resolve_member_stats(after, 0)['attack'] == pytest.approx(base_atk_r1)


def test_emerald_orb_battle_expiry_and_refresh():
    mona = _member('mona', 'emeraldorb', refinement=1)
    amber = _member('amber', 'ravenbow')
    # 安柏满蓄重击（hit_frames=[96], duration=96）挂火，第 96 帧切莫娜（即刻施放普攻1，hit_frames=[11], duration=29）
    # 莫娜第 107 帧命中触发蒸发，持续 720 帧：第 107 + 720 = 827 帧仍生效，第 828 帧失效。
    battle_boundary = simulate_battle(BattleRequest(
        party=[amber, mona],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor='amber', action='charged_attack'),
            Swap(actor='mona'),
            ActionCommand(actor='mona', action='normal_attack_1'),  # 第 96 帧施放，第 107 帧命中，第 125 帧结束
            Wait(frames=827 - 11 - 125),
            ActionCommand(actor='mona', action='normal_attack_1'),  # 第 816 帧施放，第 827 帧命中
            ActionCommand(actor='mona', action='normal_attack_1'),  # 第 834 帧施放（transition_frames.normal=18），第 845 帧命中
        ])],
        log_mode='full',
    ))
    assert battle_boundary.completed, battle_boundary.error
    mona_hits = [e for e in battle_boundary.logs if e.kind == 'damage' and e.actor == mona.character.id]
    assert len(mona_hits) == 3
    # 第 107 帧普攻在触发前不吃自己触发的加成
    assert '翡玉法球·激流' not in [b['name'] for b in mona_hits[0].details['buff_usages']]
    # 第 827 帧（到期当帧）仍然吃加成
    assert '翡玉法球·激流' in [b['name'] for b in mona_hits[1].details['buff_usages']]
    # 第 845 帧（已过第 828 帧到期）不再吃加成
    assert '翡玉法球·激流' not in [b['name'] for b in mona_hits[2].details['buff_usages']]

    # 重复触发刷新：第 107 帧触发后，第 500 帧左右挂火再触发，第 845 帧依然有加成
    battle_refresh = simulate_battle(BattleRequest(
        party=[amber, mona],
        enemy=Enemy(level=90),
        rotations=[Rotation(steps=[
            ActionCommand(actor='amber', action='charged_attack'),
            Swap(actor='mona'),
            ActionCommand(actor='mona', action='normal_attack_1'),
            Wait(frames=300),
            Swap(actor='amber'),
            ActionCommand(actor='amber', action='charged_attack'),
            Swap(actor='mona'),
            ActionCommand(actor='mona', action='normal_attack_1'),  # 刷新窗口
            Wait(frames=400),
            ActionCommand(actor='mona', action='normal_attack_1'),
        ])],
        log_mode='full',
    ))
    assert battle_refresh.completed, battle_refresh.error
    refresh_hits = [e for e in battle_refresh.logs if e.kind == 'damage' and e.actor == mona.character.id]
    assert '翡玉法球·激流' in [b['name'] for b in refresh_hits[-1].details['buff_usages']]
