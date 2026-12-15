"""六把四星长柄武器测试：宗室猎枪、龙脊长枪、千岩长枪、断浪长鳍、峡湾长歌、风信之锋。"""
import copy
import pytest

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
from gi_simulator.catalog.mechanisms import list_mechanisms, live_mechanism_ids
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.ballad_of_the_fjords.definition import (
    MECHANISMS as FJORDS_MECHANISMS,
)
from gi_simulator.equipment.weapons.ballad_of_the_fjords.validation import (
    validate_passive as validate_fjords,
)
from gi_simulator.equipment.weapons.lithic.definition import (
    SPEAR_MECHANISMS as LITHIC_SPEAR_MECHANISMS,
)
from gi_simulator.equipment.weapons.lithic.validation import validate_passive as validate_lithic
from gi_simulator.equipment.weapons.missive_windspear.definition import (
    BUFF_DURATION as MISSIVE_DURATION,
    MECHANISMS as MISSIVE_MECHANISMS,
    WINDOW_KEY as MISSIVE_WINDOW_KEY,
)
from gi_simulator.equipment.weapons.missive_windspear.mechanics import expire_missive_windspear
from gi_simulator.equipment.weapons.missive_windspear.validation import (
    validate_passive as validate_missive,
)
from gi_simulator.equipment.weapons.royal.definition import (
    SPEAR_MECHANISMS as ROYAL_SPEAR_MECHANISMS,
)
from gi_simulator.equipment.weapons.royal.validation import validate_passive as validate_royal
from gi_simulator.equipment.weapons.snowtombed_starsilver.definition import (
    DRAGONSPINE_MECHANISMS,
    cooldown_key_for,
)
from gi_simulator.equipment.weapons.snowtombed_starsilver.models import SnowtombedStarsilverInputs
from gi_simulator.equipment.weapons.snowtombed_starsilver.validation import (
    validate_passive as validate_starsilver,
)
from gi_simulator.equipment.weapons.wavebreaker.definition import (
    SPEAR_MECHANISMS as WAVEBREAKER_SPEAR_MECHANISMS,
)
from gi_simulator.equipment.weapons.wavebreaker.validation import (
    validate_passive as validate_wavebreaker,
)
from gi_simulator.catalog.mechanisms import live_mechanism_ids
from gi_simulator.extensions.registry import equipment
from enka.enums.gi import Element, FightPropType
from gi_simulator.models.reactions import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild


def _member(char_key, weapon_key, *, refinement=5, always_proc=False, level=90):
    return PartyMember(
        character=load_character(char_key, level=level),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement, always_proc=always_proc),
    )


def _dummy_skill(*, element=Element.NONE, damage_type='normal', multiplier=100.0):
    return Skill(name='测试攻击', element=element, damage_type=damage_type, multiplier=multiplier)


# ---------------------------------------------------------------------------
# 1. R1～R5 参数校验、描述模板与注册检查
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('key,validator,expected_ranks', [
    ('royalspear', validate_royal, [[8.0], [10.0], [12.0], [14.0], [16.0]]),
    ('dragonspinespear', validate_starsilver, [
        [60.0, 80.0, 200.0], [70.0, 95.0, 240.0], [80.0, 110.0, 280.0], [90.0, 125.0, 320.0], [100.0, 140.0, 360.0],
    ]),
    ('lithicspear', validate_lithic, [[7.0, 3.0], [8.0, 4.0], [9.0, 5.0], [10.0, 6.0], [11.0, 7.0]]),
    ('wavebreakersfin', validate_wavebreaker, [
        [0.12, 40.0], [0.15, 50.0], [0.18, 60.0], [0.21, 70.0], [0.24, 80.0],
    ]),
    ('balladofthefjords', validate_fjords, [[120.0], [150.0], [180.0], [210.0], [240.0]]),
    ('missivewindspear', validate_missive, [
        [12.0, 48.0], [15.0, 60.0], [18.0, 72.0], [21.0, 84.0], [24.0, 96.0],
    ]),
])
def test_r1_to_r5_parameters_and_description_tamper(key, validator, expected_ranks):
    record = read_json(f'ChineseSimplified/weapons/{key}.json')
    for rank in range(1, 6):
        assert validator(record[f'r{rank}'], rank) == expected_ranks[rank - 1]

    tampered = copy.deepcopy(record['r1'])
    tampered['description'] = '描述已修改'
    with pytest.raises(ValueError):
        validator(tampered, 1)


@pytest.mark.parametrize('key,mechanisms', [
    ('royalspear', ROYAL_SPEAR_MECHANISMS),
    ('dragonspinespear', DRAGONSPINE_MECHANISMS),
    ('lithicspear', LITHIC_SPEAR_MECHANISMS),
    ('wavebreakersfin', WAVEBREAKER_SPEAR_MECHANISMS),
    ('balladofthefjords', FJORDS_MECHANISMS),
    ('missivewindspear', MISSIVE_MECHANISMS),
])
def test_mechanisms_registered_and_metadata_is_polearm(key, mechanisms):
    reg = equipment()[f'weapon:{key}']
    assert reg.metadata.weapon_type == 'WEAPON_POLE'
    all_ids = {m.id for m in list_mechanisms()}
    for item in mechanisms:
        assert item['id'] in all_ids
    if key == 'wavebreakersfin':
        assert 'weapon:wavebreakersfin.burst_damage' in live_mechanism_ids()
    if key == 'balladofthefjords':
        assert 'weapon:balladofthefjords.em_boost' not in live_mechanism_ids()


# ---------------------------------------------------------------------------
# 2. 宗室猎枪 royalspear
# ---------------------------------------------------------------------------

def test_royalspear_stacks_icd_crit_reset_and_isolation():
    xl = _member('xiangling', 'royalspear', refinement=1)  # +8% 暴击率/层
    rosaria = _member('rosaria', 'royalspear', refinement=5)  # +16% 暴击率/层
    xl_id = xl.character.id
    rosaria_id = rosaria.character.id

    base_stats = resolve_member_stats(ActionRequest(action=_dummy_skill(), party=[xl, rosaria]), 0)
    req = ActionRequest(action=_dummy_skill(), party=[xl, rosaria], active_index=1)  # 香菱在后台
    for expected_stacks in (1, 2):
        res = calculate_action(req)
        # 后台命中也计入
        req = apply_action_result(req, res)
        assert req.equipment_states[xl_id].effect('weapon:royalspear').stacks == expected_stacks
        assert rosaria_id not in req.equipment_states
        # 模拟 0.3s 到期
        req.equipment_states[xl_id].effect('weapon:royalspear').ready = True
    stats_2 = resolve_member_stats(req, 0)
    assert stats_2['crit_rate'] == pytest.approx(base_stats['crit_rate'] + 0.16)

    # 暴击清空层数（且未暴击叠层未满 5 层时也可直接清空）
    crit_res = calculate_action(ActionRequest(
        action=_dummy_skill(),
        party=req.party,
        equipment_states=req.equipment_states,
        hit_contexts=[HitContext(hit=True, critical=True)],
    ))
    req = apply_action_result(req, crit_res)
    assert req.equipment_states[xl_id].effect('weapon:royalspear').stacks == 0

    # 按帧战斗：0.3s = 18 帧限频（在第 0 帧与第 18 帧普攻，第 1 击未暴击后第 18 帧普攻前刚好到期）
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xiangling', level=90), weapon=WeaponBuild(key='royalspear', refinement=1))],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=1),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=30),
        ])],
        seed=0,
        log_mode='full',
    ))
    assert out.completed, out.error
    # 香菱 N1 第 1 击在 10 帧，如果未暴击则 10+18=28 帧限频结束；紧接着的第二次 N1 在 1+21=22 帧开始，命中在 31 帧（>28）
    # 确认没有超过 5 层且状态正常记录
    assert out.final_state['equipment'][str(xl_id)]['effects']['weapon:royalspear']['stacks'] <= 5


# ---------------------------------------------------------------------------
# 3. 龙脊长枪 dragonspinespear
# ---------------------------------------------------------------------------

def test_dragonspinespear_explicit_auras_cooldown_and_isolation():
    xl_r1 = _member('xiangling', 'dragonspinespear', refinement=1)
    xl_id = xl_r1.character.id

    for auras, expected_mult in (
        (('cryo',), 200.0),
        (('frozen',), 200.0),
        (('pyro',), 80.0),
        ((), 80.0),
    ):
        res = calculate_action(ActionRequest(
            action=_dummy_skill(damage_type='normal'),
            party=[xl_r1],
            hit_contexts=[HitContext(
                enemy_auras=auras,
                equipment_inputs={xl_id: {'weapon:dragonspinespear': SnowtombedStarsilverInputs(ready=True, proc=True)}},
            )],
        ))
        assert len(res.state_events) == 1
        assert res.state_events[0].key == cooldown_key_for('dragonspinespear')
        assert res.state_events[0].amount == expected_mult

    # 概率失败不进冷却
    fail_res = calculate_action(ActionRequest(
        action=_dummy_skill(damage_type='charged'),
        party=[xl_r1],
        hit_contexts=[HitContext(
            enemy_auras=('cryo',),
            equipment_inputs={xl_id: {'weapon:dragonspinespear': SnowtombedStarsilverInputs(ready=True, proc=False)}},
        )],
    ))
    assert fail_res.state_events == []

    # 战技不触发，后台不触发
    skill_res = calculate_action(ActionRequest(
        action=_dummy_skill(damage_type='skill'),
        party=[xl_r1],
        hit_contexts=[HitContext(
            equipment_inputs={xl_id: {'weapon:dragonspinespear': SnowtombedStarsilverInputs(ready=True, proc=True)}},
        )],
    ))
    assert skill_res.state_events == []

    off_field_res = calculate_action(ActionRequest(
        action=_dummy_skill(damage_type='normal'),
        party=[_member('bennett', 'aquilafavonia'), xl_r1],
        caster_index=1,
        active_index=0,
        hit_contexts=[HitContext(
            equipment_inputs={xl_id: {'weapon:dragonspinespear': SnowtombedStarsilverInputs(ready=True, proc=True)}},
        )],
    ))
    assert off_field_res.state_events == []

    # 按帧战斗：R5 在冰附着下造成 360% 倍率物理伤害，且与雪葬的星银冷却键隔离
    eula = PartyMember(character=load_character('eula', level=90), weapon=WeaponBuild(key='snowtombedstarsilver', refinement=5))
    rosaria = PartyMember(character=load_character('rosaria', level=90), weapon=WeaponBuild(key='dragonspinespear', refinement=5))
    out = simulate_battle(BattleRequest(
        party=[rosaria, eula],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal_attack_1'),
            Swap(actor='eula'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
        seed=0,
        log_mode='full',
    ))
    assert out.completed, out.error
    dragon_procs = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '龙脊长枪·霜葬']
    silver_procs = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '雪葬的星银·霜葬']
    assert len(dragon_procs) == 1
    assert len(silver_procs) == 1

    exp = calculate_action(ActionRequest(
        party=[rosaria, eula],
        action=Skill(name='龙脊长枪·霜葬', multiplier=360.0, element=Element.NONE),
        enemy=Enemy(),
    )).damages[0]
    assert dragon_procs[0].details['amount'] == pytest.approx(
        exp.critical if dragon_procs[0].details['critical'] else exp.non_critical
    )


# ---------------------------------------------------------------------------
# 4. 千岩长枪 lithicspear
# ---------------------------------------------------------------------------

def test_lithicspear_liyue_count_and_zero_stacks():
    # 2 名璃月（香菱 + 重云），R5 每层 +11% 攻击力、+7% 暴击率
    party_2 = [
        _member('xiangling', 'lithicspear', refinement=5),
        _member('chongyun', 'sacrificialgreatsword'),
        _member('bennett', 'aquilafavonia'),
    ]
    req_2 = ActionRequest(action=_dummy_skill(), party=party_2)
    stats_2 = resolve_member_stats(req_2, 0)
    assert stats_2['crit_rate'] == pytest.approx(0.05 + 2 * 0.07)

    # 0 名璃月：雷电将军 + 班尼特，不触发且记录 no_liyue_members
    collector = TraceCollector('full')
    party_0 = [_member('raidenshogun', 'lithicspear', refinement=1), _member('bennett', 'aquilafavonia')]
    req_0 = ActionRequest(action=_dummy_skill(), party=party_0)
    stats_0 = resolve_member_stats(req_0, 0)
    assert stats_0['crit_rate'] == pytest.approx(0.05)
    calculate_action(req_0, explanation=collector)
    assert any(
        e.source == 'weapon:lithicspear' and e.status == 'skipped' and e.details.get('reason') == 'no_liyue_members'
        for e in collector.entries
    )


# ---------------------------------------------------------------------------
# 5. 断浪长鳍 wavebreakersfin
# ---------------------------------------------------------------------------

def test_wavebreakersfin_energy_sum_cap_and_non_burst_excluded():
    # 香菱 80 + 重云 40 + 菲谢尔 60 + 行秋 80 = 260 能量（无元素共鸣）；R5 每点 0.24% -> 62.4%
    party = [
        _member('xiangling', 'wavebreakersfin', refinement=5),
        _member('chongyun', 'sacrificialgreatsword'),
        _member('fischl', 'favoniuswarbow'),
        _member('xingqiu', 'sacrificialsword'),
    ]
    burst_skill = _dummy_skill(element=Element.PYRO, damage_type='burst')
    normal_skill = _dummy_skill(element=Element.PYRO, damage_type='normal')

    dmg_burst_260 = calculate_action(ActionRequest(action=burst_skill, party=party)).damages[0].non_critical
    dmg_normal_260 = calculate_action(ActionRequest(action=normal_skill, party=party)).damages[0].non_critical

    # 仅香菱自己（80 能量，R5 -> +19.2% 爆发增伤）；普通攻击不受影响应与 4 人队完全一致
    party_solo = [_member('xiangling', 'wavebreakersfin', refinement=5)]
    dmg_burst_80 = calculate_action(ActionRequest(action=burst_skill, party=party_solo)).damages[0].non_critical
    dmg_normal_80 = calculate_action(ActionRequest(action=normal_skill, party=party_solo)).damages[0].non_critical
    assert dmg_normal_260 == pytest.approx(dmg_normal_80)
    # 260 能量（62.4% 增伤）与 80 能量（19.2% 增伤）的比值应精确等于 (1 + 0.624) / (1 + 0.192)
    assert dmg_burst_260 / dmg_burst_80 == pytest.approx((1 + 260 * 0.0024) / (1 + 80 * 0.0024))

    # 能量为 0 的角色（玛薇卡）计为 0；4 人高能量总和封顶 40%（R1）
    party_cap = [
        _member('xiangling', 'wavebreakersfin', refinement=1),  # 80
        _member('raidenshogun', 'favoniuslance'),  # 90
        _member('xingqiu', 'sacrificialsword'),  # 80
        _member('yaemiko', 'kagurasverity'),  # 90 -> 总和 340 * 0.12 = 40.8% -> 封顶 40%
    ]
    party_mavuika = [
        _member('xiangling', 'wavebreakersfin', refinement=1),  # 80 * 0.12 = 9.6%
        _member('mavuika', 'wolfsgravestone'),  # 0 (但双火+25%攻击，改用行秋作0充能对照不合适；直接与无共鸣单人香菱比)
    ]
    # 使用无火队友的 0 能量丝柯克（energy_resource='none'）+ 香菱，无双火共鸣
    party_skirk = [
        _member('xiangling', 'wavebreakersfin', refinement=1),  # 80 * 0.12 = 9.6%
        _member('skirk', 'mistsplitterreforged'),  # 0
    ]
    dmg_cap = calculate_action(ActionRequest(action=burst_skill, party=party_cap)).damages[0].non_critical
    dmg_skirk = calculate_action(ActionRequest(action=burst_skill, party=party_skirk)).damages[0].non_critical
    assert dmg_cap / dmg_skirk == pytest.approx((1 + 0.40) / (1 + 80 * 0.0012))


# ---------------------------------------------------------------------------
# 6. 峡湾长歌 balladofthefjords
# ---------------------------------------------------------------------------

def test_balladofthefjords_element_count_and_traveler():
    # 香菱 90 级突破自带 96 点元素精通；3 种不同元素（火 + 冰 + 风）：R5 +240 精通
    party_3 = [
        _member('xiangling', 'balladofthefjords', refinement=5),
        _member('chongyun', 'sacrificialgreatsword'),
        _member('bennett', 'aquilafavonia'),
        _member('sucrose', 'thrillingtalesofdragonslayers'),
    ]
    xl_base_em = party_3[0].character.stats[FightPropType.FIGHT_PROP_ELEMENT_MASTERY].value
    assert xl_base_em == pytest.approx(96.0)
    stats_3 = resolve_member_stats(ActionRequest(action=_dummy_skill(), party=party_3), 0)
    assert stats_3['elemental_mastery'] == pytest.approx(xl_base_em + 240.0)
    # 队友不吃加成
    assert resolve_member_stats(ActionRequest(action=_dummy_skill(), party=party_3), 1)['elemental_mastery'] == pytest.approx(0.0)

    # 少于 3 种元素（火 + 火 + 冰）：不触发
    collector = TraceCollector('full')
    party_2 = [
        _member('xiangling', 'balladofthefjords', refinement=5),
        _member('bennett', 'aquilafavonia'),
        _member('chongyun', 'sacrificialgreatsword'),
    ]
    req_2 = ActionRequest(action=_dummy_skill(), party=party_2)
    stats_2 = resolve_member_stats(req_2, 0)
    assert stats_2['elemental_mastery'] == pytest.approx(xl_base_em)
    calculate_action(req_2, explanation=collector)
    assert any(
        e.source == 'weapon:balladofthefjords' and e.details.get('reason') == 'fewer_than_three_elements'
        for e in collector.entries
    )

    # 旅行者按当前元素计：香菱(火) + 班尼特(火) + 风主(风) = 2 种 -> 不触发；换岩主(岩) + 冰 -> 3 种触发
    party_traveler_2 = [
        _member('xiangling', 'balladofthefjords', refinement=1),
        _member('bennett', 'aquilafavonia'),
        PartyMember(character=load_character('traveleranemo', level=90)),
    ]
    assert resolve_member_stats(ActionRequest(action=_dummy_skill(), party=party_traveler_2), 0)['elemental_mastery'] == pytest.approx(xl_base_em)

    party_traveler_3 = [
        _member('xiangling', 'balladofthefjords', refinement=1),
        _member('chongyun', 'sacrificialgreatsword'),
        PartyMember(character=load_character('travelergeo', level=90)),
    ]
    assert resolve_member_stats(ActionRequest(action=_dummy_skill(), party=party_traveler_3), 0)['elemental_mastery'] == pytest.approx(xl_base_em + 120.0)


# ---------------------------------------------------------------------------
# 7. 风信之锋 missivewindspear
# ---------------------------------------------------------------------------

def test_missivewindspear_reaction_on_field_refresh_expiry_and_isolation():
    xl = _member('xiangling', 'missivewindspear', refinement=5)  # +24% ATK, +96 EM
    rosaria = _member('rosaria', 'missivewindspear', refinement=1)  # +12% ATK, +48 EM
    xl_id = xl.character.id
    rosaria_id = rosaria.character.id

    base_req = ActionRequest(action=_dummy_skill(), party=[xl, rosaria], active_index=0)
    base_stats_xl = resolve_member_stats(base_req, 0)
    base_stats_ros = resolve_member_stats(base_req, 1)

    # 1) 后台触发反应不生效
    off_field_req = ActionRequest(action=_dummy_skill(), party=[xl, rosaria], active_index=1)
    off_res = record_combat_events(off_field_req, [
        ReactionEvent(source_id=xl_id, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    ])
    after_off = apply_action_result(off_field_req, off_res)
    assert after_off.equipment_states == {}

    # 2) 持续燃烧（ongoing=True）不触发
    ongoing_res = record_combat_events(base_req, [
        ReactionEvent(source_id=xl_id, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True),
    ])
    after_ongoing = apply_action_result(base_req, ongoing_res)
    assert after_ongoing.equipment_states == {}

    # 3) 在场触发任意反应（例如超绽放）激活 10 秒加成，且不污染输入与队友状态
    react_res = record_combat_events(base_req, [
        ReactionEvent(source_id=xl_id, reaction=Reaction.HYPERBLOOM, elements=['hydro', 'dendro', 'electro']),
    ])
    assert base_req.equipment_states == {}  # 原请求未被修改
    assert len(react_res.state_events) == 1
    assert react_res.state_events[0].key == MISSIVE_WINDOW_KEY
    assert react_res.state_events[0].operation == 'refresh'
    assert react_res.state_events[0].duration == MISSIVE_DURATION

    active_req = apply_action_result(base_req, react_res)
    assert active_req.equipment_states[xl_id].effect('weapon:missivewindspear').active is True
    assert rosaria_id not in active_req.equipment_states

    buffed_xl = resolve_member_stats(active_req, 0)
    _, weapon_atk, _, _ = resolve_weapon_properties(xl.weapon)
    total_base_atk = xl.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value + weapon_atk
    assert buffed_xl['attack'] == pytest.approx(base_stats_xl['attack'] + total_base_atk * 0.24)
    assert buffed_xl['elemental_mastery'] == pytest.approx(base_stats_xl['elemental_mastery'] + 96.0)
    assert resolve_member_stats(active_req, 1)['elemental_mastery'] == pytest.approx(base_stats_ros['elemental_mastery'])

    # 4) 到期清除
    expired_req = expire_missive_windspear(active_req, xl_id)
    assert expired_req.equipment_states[xl_id].effect('weapon:missivewindspear').active is False
    assert resolve_member_stats(expired_req, 0)['elemental_mastery'] == pytest.approx(base_stats_xl['elemental_mastery'])


def test_missivewindspear_battle_refresh_and_expiry_boundary():
    xl = PartyMember(character=load_character('xiangling', level=90), weapon=WeaponBuild(key='missivewindspear', refinement=5))
    xq = PartyMember(character=load_character('xingqiu', level=90), weapon=WeaponBuild(key='sacrificialsword', refinement=5))
    xl_id = xl.character.id

    def _run(wait_frames):
        return simulate_battle(BattleRequest(
            party=[xq, xl],
            rotations=[Rotation(steps=[
                ActionCommand(action='skill'),  # 行秋战技挂水
                Swap(actor='xiangling'),
                ActionCommand(action='skill'),  # 香菱放锅巴第 1 喷在场触发蒸发
                Wait(frames=100),
                Swap(actor='xingqiu'),  # 切回行秋，后续锅巴喷火在后台不刷新风信之锋
                Wait(frames=wait_frames),
            ])],
            seed=0,
            log_mode='full',
        ))

    out_probe = _run(10)
    assert out_probe.completed, out_probe.error
    procs = [e.frame for e in out_probe.logs if e.kind == 'state' and e.details.get('key') == MISSIVE_WINDOW_KEY]
    assert len(procs) == 1
    proc_frame = procs[0]
    delta_at_boundary = (proc_frame + 599) - (out_probe.duration_frames - 10)
    out_before_600 = _run(delta_at_boundary)
    assert out_before_600.duration_frames == proc_frame + 599
    assert out_before_600.final_state['equipment'][str(xl_id)]['effects']['weapon:missivewindspear']['active'] is True

    out_at_600 = _run(delta_at_boundary + 1)
    assert out_at_600.duration_frames == proc_frame + 600
    assert out_at_600.final_state['equipment'][str(xl_id)]['effects']['weapon:missivewindspear']['active'] is False
    expiries = [e.frame for e in out_at_600.logs if e.kind == 'state_expire' and e.details.get('key') == MISSIVE_WINDOW_KEY]
    assert expiries == [proc_frame + 600]
