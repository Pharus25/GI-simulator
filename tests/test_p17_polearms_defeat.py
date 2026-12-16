"""P17 三星武器 A（白铁大剑、反曲弓、甲级宝珏、黑缨枪、钺矛、白缨枪、异世界行记）单元测试与按帧战斗验证。"""
import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    HealthState,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.reaction_runtime import observe_reaction_damage
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.black_tassel.definition import (
    MECHANISMS as BLACK_TASSEL_MECHANISMS,
    passive_summary as black_tassel_summary,
)
from gi_simulator.equipment.weapons.black_tassel.models import BlackTasselInputs
from gi_simulator.equipment.weapons.black_tassel.validation import validate_passive as validate_black_tassel
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties, weapon_stats
from gi_simulator.equipment.weapons.halberd.definition import (
    MECHANISMS as HALBERD_MECHANISMS,
    passive_summary as halberd_summary,
)
from gi_simulator.equipment.weapons.halberd.models import HalberdInputs
from gi_simulator.equipment.weapons.halberd.validation import validate_passive as validate_halberd
from gi_simulator.equipment.weapons.otherworldly_story.definition import (
    MECHANISMS as OTHERWORLDLY_MECHANISMS,
    passive_summary as otherworldly_summary,
)
from gi_simulator.equipment.weapons.otherworldly_story.validation import validate_passive as validate_otherworldly
from gi_simulator.equipment.weapons.twin_nephrite.definition import (
    MECHANISMS as TWIN_NEPHRITE_MECHANISMS,
    passive_summary as twin_nephrite_summary,
)
from gi_simulator.equipment.weapons.twin_nephrite.mechanics import expire_twin_nephrite
from gi_simulator.equipment.weapons.twin_nephrite.models import TwinNephriteInputs
from gi_simulator.equipment.weapons.twin_nephrite.validation import validate_passive as validate_twin_nephrite
from gi_simulator.equipment.weapons.white_iron_greatsword.definition import (
    MECHANISMS as WHITE_IRON_MECHANISMS,
    RECURVE_MECHANISMS,
    passive_summary as white_iron_summary,
)
from gi_simulator.equipment.weapons.white_iron_greatsword.models import WhiteIronGreatswordInputs
from gi_simulator.equipment.weapons.white_iron_greatsword.validation import validate_passive as validate_white_iron
from gi_simulator.equipment.weapons.white_tassel.definition import (
    MECHANISMS as WHITE_TASSEL_MECHANISMS,
    passive_summary as white_tassel_summary,
)
from gi_simulator.equipment.weapons.white_tassel.validation import validate_passive as validate_white_tassel
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.reactions import Reaction, ReactionDamageBreakdown, ReactionDamageResult
from gi_simulator.models.weapons import WeaponBuild


def _member(char_key, weapon_key, refinement=1, *, buffs=()):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement),
        buffs=list(buffs),
    )


def _health_state(member, ratio=0.5):
    hp = resolve_member_stats(ActionRequest(
        party=[member],
        action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)['hp']
    return {member.character.id: HealthState(current=hp * ratio, maximum=hp)}


def _action_request(
    party, *, action, caster_index=0, active_index=0, hit=True,
    equipment_inputs=None, hit_equipment_inputs=None, health_states=None,
):
    hit_contexts = [HitContext(hit=hit, critical=False, equipment_inputs=hit_equipment_inputs or {})]
    return ActionRequest(
        party=party,
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        hit=hit,
        enemy=Enemy(level=90),
        hit_contexts=hit_contexts,
        equipment_inputs=equipment_inputs or {},
        health_states=health_states or {},
    )


def _damage_math(base_dmg, dmg_bonus_pct, *, enemy_level=90, char_level=90, res=0.10):
    def_mult = (char_level + 100) / ((char_level + 100) + (enemy_level + 100))
    return base_dmg * (1 + dmg_bonus_pct / 100) * def_mult * (1 - res)


def _base_attack(member):
    return (
        fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
        + weapon_stats(member.character, member.weapon)['base_attack']
    )


# --- 1. 参数、描述校验与机制注册 ---


def test_r1_to_r5_parameters_validation_and_mechanisms():
    white_iron = [resolve_weapon_properties(WeaponBuild(key='whiteirongreatsword', refinement=r))[3] for r in range(1, 6)]
    assert white_iron == [[8.0], [10.0], [12.0], [14.0], [16.0]]
    assert white_iron_summary(white_iron[0]) == {'healing_from_max_hp': 8.0}

    recurve = [resolve_weapon_properties(WeaponBuild(key='recurvebow', refinement=r))[3] for r in range(1, 6)]
    assert recurve == [[8.0], [10.0], [12.0], [14.0], [16.0]]
    assert white_iron_summary(recurve[0]) == {'healing_from_max_hp': 8.0}

    twin = [resolve_weapon_properties(WeaponBuild(key='twinnephrite', refinement=r))[3] for r in range(1, 6)]
    assert twin == [[12.0], [14.0], [16.0], [18.0], [20.0]]
    assert twin_nephrite_summary(twin[0]) == {'attack_percent': 12.0, 'duration': 15}

    black_tassel = [resolve_weapon_properties(WeaponBuild(key='blacktassel', refinement=r))[3] for r in range(1, 6)]
    assert black_tassel == [[40.0], [50.0], [60.0], [70.0], [80.0]]
    assert black_tassel_summary(black_tassel[0]) == {'slime_damage_bonus': 40.0}

    halberd = [resolve_weapon_properties(WeaponBuild(key='halberd', refinement=r))[3] for r in range(1, 6)]
    assert halberd == [[160.0], [200.0], [240.0], [280.0], [320.0]]
    assert halberd_summary(halberd[0]) == {'damage_from_attack': 160.0, 'cooldown': 10}

    white_tassel = [resolve_weapon_properties(WeaponBuild(key='whitetassel', refinement=r))[3] for r in range(1, 6)]
    assert white_tassel == [[24.0], [30.0], [36.0], [42.0], [48.0]]
    assert white_tassel_summary(white_tassel[0]) == {'normal_damage_bonus': 24.0}

    otherworldly = [resolve_weapon_properties(WeaponBuild(key='otherworldlystory', refinement=r))[3] for r in range(1, 6)]
    assert otherworldly == [[1.0], [1.25], [1.5], [1.75], [2.0]]
    assert otherworldly_summary(otherworldly[0]) == {'healing_from_max_hp': 1.0}

    for key, fn in (
        ('whiteirongreatsword', validate_white_iron),
        ('recurvebow', validate_white_iron),
        ('twinnephrite', validate_twin_nephrite),
        ('blacktassel', validate_black_tassel),
        ('halberd', validate_halberd),
        ('whitetassel', validate_white_tassel),
        ('otherworldlystory', validate_otherworldly),
    ):
        record = read_weapon_data(key)[0]['r1']
        with pytest.raises(ValueError):
            fn({**record, 'description': '被篡改的描述'}, 1)
        with pytest.raises(ValueError):
            fn({**record, 'values': []}, 1)

    for key, mechs in (
        ('whiteirongreatsword', WHITE_IRON_MECHANISMS),
        ('recurvebow', RECURVE_MECHANISMS),
        ('twinnephrite', TWIN_NEPHRITE_MECHANISMS),
        ('blacktassel', BLACK_TASSEL_MECHANISMS),
        ('halberd', HALBERD_MECHANISMS),
        ('whitetassel', WHITE_TASSEL_MECHANISMS),
        ('otherworldlystory', OTHERWORLDLY_MECHANISMS),
    ):
        assert equipment_registration(f'weapon:{key}').mechanisms_loader is not None
        for m in mechs:
            assert m['id'].startswith(f'weapon:{key}.')
            assert resolve(m['implementation'])


# --- 2. 白铁大剑 whiteirongreatsword 与 反曲弓 recurvebow ---


@pytest.mark.parametrize(('char_key', 'weapon_key', 'refinement', 'pct'), [
    ('razor', 'whiteirongreatsword', 1, 0.08),
    ('razor', 'whiteirongreatsword', 5, 0.16),
    ('fischl', 'recurvebow', 1, 0.08),
    ('fischl', 'recurvebow', 5, 0.16),
])
def test_white_iron_and_recurve_defeat_heal_r1_r5_and_consumption(char_key, weapon_key, refinement, pct):
    holder = _member(char_key, weapon_key, refinement=refinement)
    teammate = _member('kaeya', 'coolsteel')
    party = [holder, teammate]
    holder_id = holder.character.id
    skill = Skill(name='斩击', multiplier=100.0, element=Element.NONE, damage_type='normal')
    health = {**_health_state(holder, 0.5), **_health_state(teammate, 1.0)}
    max_hp = health[holder_id].maximum
    source = f'weapon:{weapon_key}'
    defeated_input = {holder_id: {source: WhiteIronGreatswordInputs(enemy_defeated=True)}}

    # 正例：在场命中击败敌人，恢复装备者生命值上限 * pct，并消费输入
    req = _action_request(party, action=skill, equipment_inputs=defeated_input, health_states=health)
    res = calculate_action(req)
    assert res.health_states[holder_id].current == pytest.approx(health[holder_id].current + max_hp * pct)

    # 同一输入被消费，连续执行不再重复治疗
    after = apply_action_result(req, res)
    assert after.equipment_inputs == {}
    res_again = calculate_action(after)
    assert res_again.health_states[holder_id].current == pytest.approx(res.health_states[holder_id].current)

    # 无输入不触发
    no_input_res = calculate_action(_action_request(party, action=skill, health_states=health))
    assert no_input_res.health_states[holder_id].current == pytest.approx(health[holder_id].current)

    # 后台不触发（且输入被消费）
    off_req = _action_request(
        party, action=skill, caster_index=0, active_index=1,
        equipment_inputs=defeated_input, health_states=health,
    )
    off_res = calculate_action(off_req)
    assert off_res.health_states[holder_id].current == pytest.approx(health[holder_id].current)
    assert apply_action_result(off_req, off_res).equipment_inputs == {}

    # 未命中不触发
    miss_req = _action_request(
        party, action=skill, hit=False, equipment_inputs=defeated_input, health_states=health,
    )
    miss_res = calculate_action(miss_req)
    assert miss_res.health_states[holder_id].current == pytest.approx(health[holder_id].current)


# --- 3. 甲级宝珏 twinnephrite ---


@pytest.mark.parametrize(('refinement', 'expected_atk_pct'), [(1, 12.0), (5, 20.0)])
def test_twin_nephrite_r1_r5_refresh_off_field_and_expiry(refinement, expected_atk_pct):
    mona = _member('mona', 'twinnephrite', refinement=refinement)
    kaeya = _member('kaeya', 'coolsteel')
    party = [mona, kaeya]
    mona_id = mona.character.id
    skill = Skill(name='水击', multiplier=100.0, element=Element.HYDRO, damage_type='normal')
    defeated_input = {mona_id: {'weapon:twinnephrite': TwinNephriteInputs(enemy_defeated=True)}}

    base_req = _action_request(party, action=skill)
    base_stats = resolve_member_stats(base_req, 0)
    base_atk = _base_attack(mona)

    # 正例：在场命中击败敌人触发 15 秒攻击力加成
    req1 = _action_request(party, action=skill, equipment_inputs=defeated_input)
    res1 = calculate_action(req1)
    assert [(e.key, e.operation, e.duration) for e in res1.state_events] == [('twinnephrite.atk', 'refresh', 15)]
    after1 = apply_action_result(req1, res1)
    assert after1.equipment_states[mona_id].effect('weapon:twinnephrite').active is True
    assert after1.equipment_inputs == {}

    buffed_stats = resolve_member_stats(after1, 0)
    assert buffed_stats['attack'] == pytest.approx(base_stats['attack'] + base_atk * (expected_atk_pct / 100))

    # 重复触发刷新持续时间，不叠层
    req2 = after1.model_copy(update={'equipment_inputs': defeated_input})
    res2 = calculate_action(req2)
    assert [(e.key, e.operation, e.duration) for e in res2.state_events] == [('twinnephrite.atk', 'refresh', 15)]
    after2 = apply_action_result(req2, res2)
    assert resolve_member_stats(after2, 0)['attack'] == pytest.approx(buffed_stats['attack'])

    # 显式到期后失效
    expired = expire_twin_nephrite(after2, mona_id)
    assert expired.equipment_states[mona_id].effect('weapon:twinnephrite').active is False
    assert resolve_member_stats(expired, 0)['attack'] == pytest.approx(base_stats['attack'])

    # 后台与未命中不触发
    off_req = _action_request(party, action=skill, caster_index=0, active_index=1, equipment_inputs=defeated_input)
    assert calculate_action(off_req).state_events == []
    miss_req = _action_request(party, action=skill, hit=False, equipment_inputs=defeated_input)
    assert calculate_action(miss_req).state_events == []


# --- 4. 黑缨枪 blacktassel ---


@pytest.mark.parametrize(('refinement', 'expected_bonus'), [(1, 40.0), (5, 80.0)])
def test_black_tassel_slime_damage_bonus_and_battle_inactive(refinement, expected_bonus):
    xiangling = _member('xiangling', 'blacktassel', refinement=refinement)
    party = [xiangling]
    xl_id = xiangling.character.id
    atk = resolve_member_stats(ActionRequest(
        party=party, action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)['attack']

    for dtype in ('normal', 'skill', 'burst'):
        skill = Skill(name=f'测试-{dtype}', multiplier=100.0, element=Element.PYRO, damage_type=dtype)
        base_res = calculate_action(_action_request(party, action=skill))
        slime_res = calculate_action(_action_request(
            party, action=skill,
            equipment_inputs={xl_id: {'weapon:blacktassel': BlackTasselInputs(slime_enemy=True)}},
        ))
        false_res = calculate_action(_action_request(
            party, action=skill,
            equipment_inputs={xl_id: {'weapon:blacktassel': BlackTasselInputs(slime_enemy=False)}},
        ))
        assert base_res.damages[0].non_critical == pytest.approx(_damage_math(atk, 0.0))
        assert false_res.damages[0].non_critical == pytest.approx(base_res.damages[0].non_critical)
        assert slime_res.damages[0].non_critical == pytest.approx(_damage_math(atk, expected_bonus))

    # 按帧战斗不触发（与 gcsim NoEffect 一致）
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1')])],
    ))
    assert out.completed, out.error
    dmg_log = next(e for e in out.logs if e.kind == 'damage')
    assert not any('黑缨枪' in name for name in dmg_log.details.get('buffs', []))


# --- 5. 钺矛 halberd ---


@pytest.mark.parametrize(('refinement', 'expected_mult'), [(1, 160.0), (5, 320.0)])
def test_halberd_r1_r5_conditions_off_field_and_reaction_exclusion(refinement, expected_mult):
    xiangling = _member('xiangling', 'halberd', refinement=refinement)
    kaeya = _member('kaeya', 'coolsteel')
    party = [xiangling, kaeya]
    xl_id = xiangling.character.id
    normal_skill = Skill(name='普攻', multiplier=100.0, element=Element.CRYO, damage_type='normal')

    # 未提供 ready 报错
    with pytest.raises(ValueError, match='ready'):
        calculate_action(_action_request(party, action=normal_skill))

    # 冷却中不触发
    cd_res = calculate_action(_action_request(
        party, action=normal_skill,
        hit_equipment_inputs={xl_id: {'weapon:halberd': HalberdInputs(ready=False)}},
    ))
    assert cd_res.state_events == []

    # 战技 / 爆发 / 未命中不触发
    for dtype in ('skill', 'burst'):
        non_na = Skill(name=dtype, multiplier=100.0, element=Element.PYRO, damage_type=dtype)
        assert calculate_action(_action_request(
            party, action=non_na,
            hit_equipment_inputs={xl_id: {'weapon:halberd': HalberdInputs(ready=True)}},
        )).state_events == []
    assert calculate_action(_action_request(
        party, action=normal_skill, hit=False,
        hit_equipment_inputs={xl_id: {'weapon:halberd': HalberdInputs(ready=True)}},
    )).state_events == []

    # 普攻附魔转元素仍算普攻，且后台（active_index=1）同样触发（与 gcsim 一致）
    ok_res = calculate_action(_action_request(
        party, action=normal_skill, caster_index=0, active_index=1,
        hit_equipment_inputs={xl_id: {'weapon:halberd': HalberdInputs(ready=True)}},
    ))
    assert [(e.key, e.duration) for e in ok_res.state_events] == [('halberd.cooldown', 10)]

    # 反应伤害不触发
    reaction_req = ActionRequest(
        party=party, enemy=Enemy(level=90),
        action=Skill(name='t', multiplier=0, element=Element.PYRO),
    )
    reaction_eff = ActionEffects()
    observe_reaction_damage(
        reaction_req,
        xl_id,
        ReactionDamageResult(
            non_critical=1800.0,
            critical=1800.0,
            expected=1800.0,
            effective_crit_rate=0.0,
            effective_crit_damage=0.0,
            contributions=[],
            breakdown=ReactionDamageBreakdown(
                reaction=Reaction.OVERLOADED,
                origin='indirect',
                element=Element.PYRO,
                reaction_multiplier=1.0,
                weights=[1.0],
            ),
        ),
        reaction_eff,
    )
    assert reaction_eff.state_events == []


def test_halberd_battle_delay_snapshot_and_600_frame_cooldown_boundary():
    xiangling = _member('xiangling', 'halberd', refinement=1)
    bennett = _member('bennett', 'favoniussword')
    party = [xiangling, bennett]
    stats_base = resolve_member_stats(ActionRequest(
        party=party, action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    atk_base = stats_base['attack']
    crit_mult_base = 1 + stats_base['crit_rate'] * stats_base['crit_damage']

    # 首段普攻命中后 1 帧造成物理伤害（160% 攻击力）；第 600 帧仍在冷却，第 601 帧可再次触发
    # 香菱 normal_attack_1: duration_frames=20, hit_frames=[12]；
    # 第一段在 f=12 命中并触发，冷却至 f=612 仍生效，f=613 起就绪；
    # Wait(580) 后第 2 次 normal_attack_1 在 f=600 开始，命中帧为 600+12=612（仍在冷却，不触发）；
    # 紧接着第 3 次 normal_attack_1 在 f=620 开始，命中帧为 632（冷却已过，再次触发）。
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=580),
            ActionCommand(action='normal_attack_1'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    procs = [e for e in out.logs if e.kind == 'damage' and '钺矛·沉重' in e.details.get('skill', '')]
    normals = [e for e in out.logs if e.kind == 'damage' and '钺矛·沉重' not in e.details.get('skill', '')]
    assert len(normals) == 3
    assert [n.frame for n in normals] == [12, 612, 632]
    assert len(procs) == 2
    assert procs[0].frame == normals[0].frame + 1
    assert procs[1].frame == normals[2].frame + 1
    assert procs[0].details['expected'] == pytest.approx(_damage_math(atk_base * 1.6, 0.0) * crit_mult_base)

    # 触发当帧锁面板验证：触发当帧持有攻击力 Buff，次帧（1 帧后）伤害按触发当帧面板结算
    buff_party = [PartyMember(
        character=load_character('xiangling'),
        weapon=WeaponBuild(key='halberd', level=90, ascension=6, refinement=1),
        buffs=[Buff(name='测试攻击', attack_percent=50)],
    )]
    stats_buffed = resolve_member_stats(ActionRequest(
        party=buff_party, action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)
    atk_buffed = stats_buffed['attack']
    crit_mult_buffed = 1 + stats_buffed['crit_rate'] * stats_buffed['crit_damage']
    out_snap = simulate_battle(BattleRequest(
        party=buff_party,
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=10)])],
    ))
    assert out_snap.completed, out_snap.error
    snap_proc = next(e for e in out_snap.logs if e.kind == 'damage' and '钺矛·沉重' in e.details.get('skill', ''))
    assert snap_proc.details['expected'] == pytest.approx(_damage_math(atk_buffed * 1.6, 0.0) * crit_mult_buffed)


# --- 6. 白缨枪 whitetassel ---


@pytest.mark.parametrize(('refinement', 'expected_bonus'), [(1, 24.0), (5, 48.0)])
def test_white_tassel_normal_damage_bonus_and_off_field(refinement, expected_bonus):
    xiangling = _member('xiangling', 'whitetassel', refinement=refinement)
    kaeya = _member('kaeya', 'coolsteel')
    party = [xiangling, kaeya]
    atk = resolve_member_stats(ActionRequest(
        party=party, action=Skill(name='t', multiplier=100, element=Element.NONE),
    ), 0)['attack']

    # 普攻吃加成（含后台不限在场）
    na = Skill(name='普攻', multiplier=100.0, element=Element.NONE, damage_type='normal')
    na_on = calculate_action(_action_request(party, action=na, caster_index=0, active_index=0))
    na_off = calculate_action(_action_request(party, action=na, caster_index=0, active_index=1))
    assert na_on.damages[0].non_critical == pytest.approx(_damage_math(atk, expected_bonus))
    assert na_off.damages[0].non_critical == pytest.approx(_damage_math(atk, expected_bonus))

    # 重击 / 战技 / 爆发不吃加成
    for dtype in ('charged', 'skill', 'burst'):
        other = Skill(name=dtype, multiplier=100.0, element=Element.PYRO, damage_type=dtype)
        res = calculate_action(_action_request(party, action=other))
        assert res.damages[0].non_critical == pytest.approx(_damage_math(atk, 0.0))


# --- 7. 异世界行记 otherworldlystory ---


@pytest.mark.parametrize(('refinement', 'pct'), [(1, 0.01), (5, 0.02)])
def test_otherworldly_story_heals_on_field_particles_and_ignores_off_field(refinement, pct):
    mona = _member('mona', 'otherworldlystory', refinement=refinement)
    kaeya = _member('kaeya', 'coolsteel')
    health = {**_health_state(mona, 0.5), **_health_state(kaeya, 0.5)}
    max_hp = health[mona.character.id].maximum

    # 在场拾取凯亚产出的微粒（切莫娜上场后接球）
    out_on = simulate_battle(BattleRequest(
        party=[kaeya, mona],
        enemy=Enemy(level=90),
        health_states=health,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='kaeya', action='skill'),
            Swap(actor='mona'),
            Wait(frames=120),
        ])],
    ))
    assert out_on.completed, out_on.error
    pickups = [e for e in out_on.logs if e.kind == 'particles_pickup']
    heals = [e for e in out_on.logs if e.kind == 'healing' and e.details.get('target') == mona.character.id]
    assert len(pickups) == 1
    assert len(heals) == 1
    assert heals[0].frame == pickups[0].frame
    assert heals[0].details['amount'] == pytest.approx(max_hp * pct)

    # 后台不触发：莫娜在后台时拾取微粒不治疗
    out_off = simulate_battle(BattleRequest(
        party=[kaeya, mona],
        enemy=Enemy(level=90),
        health_states=health,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='kaeya', action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert out_off.completed, out_off.error
    assert [e for e in out_off.logs if e.kind == 'healing' and e.details.get('target') == mona.character.id] == []
