"""五把四星长柄武器（元素战技与属性类）的单元测试与按帧战斗测试。"""
from copy import deepcopy
from pathlib import Path

import pytest

import importlib
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    SkillAction,
    Enemy,
    HitContext,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    Skill,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import AINO, ALBEDO, BENNETT, INEFFA, RAIDENSHOGUN, XIANGLING, XINGQIU, YUNJIN
from gi_simulator.data import weapons as weapon_data
from gi_simulator.engine.reactions import calculate_reaction_damage
from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import resolve_combat_stats
from gi_simulator.equipment.weapons.flute_of_ezpitzal.definition import (
    FOOTPRINT_MECHANISMS,
    MECHANISMS as FLUTE_MECHANISMS,
)
from gi_simulator.equipment.weapons.mountain_bracing_bolt.definition import (
    SOURCE as BOLT_SOURCE,
)
from gi_simulator.equipment.weapons.mountain_bracing_bolt.mechanics import expire_mountain_bracing_bolt
from gi_simulator.equipment.weapons.prospectors_shovel.validation import validate_passive as validate_shovel
from gi_simulator.equipment.weapons.sacrificers_staff.definition import (
    SOURCE as STAFF_SOURCE,
)
from gi_simulator.equipment.weapons.sacrificers_staff.mechanics import expire_sacrificers_staff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContext
from gi_simulator.models.skill import SkillSource

FIXTURES = Path(__file__).with_name('fixtures') / 'weapons'


@pytest.fixture(autouse=True)
def weapon_assets(monkeypatch):
    read = weapon_data.read_json
    monkeypatch.setattr(weapon_data, 'read_json', lambda path, directory=None: read(path, directory or FIXTURES))


def _member(char_id, weapon_key, *, refinement=5, crit_rate=100, **kwargs):
    return PartyMember(
        character=load_character(char_id.key if hasattr(char_id, 'key') else char_id),
        weapon=load_weapon(weapon_key, refinement=refinement),
        buffs=[Buff(name='full_crit', crit_rate=crit_rate)] if crit_rate else [],
        **kwargs,
    )


def _skill_hit(source_id, *, damage_type='skill', element='pyro', multiplier=100.0):
    return Skill(
        name=f'{damage_type}_hit',
        element=element,
        multiplier=multiplier,
        damage_type=damage_type,
    )


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述模板校验
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    'key,r1_expected,r5_expected',
    [
        ('mountainbracingbolt', [12.0, 12.0], [24.0, 24.0]),
        ('tamayurateinoohanashi', [20.0], [40.0]),
        ('footprintoftherainbow', [16.0], [32.0]),
        ('sacrificersstaff', [8.0, 6.0], [16.0, 12.0]),
        ('prospectorsshovel', [48.0, 12.0, 12.0], [96.0, 24.0, 24.0]),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    from gi_simulator.extensions.registry import equipment

    reg = equipment()[f'weapon:{key}']
    mod_name, fn_name = reg.passive_validator.split(':')
    validator = getattr(importlib.import_module(mod_name), fn_name)
    raw = weapon_data.read_json(f'ChineseSimplified/weapons/{key}.json', FIXTURES)
    assert validator(raw['r1'], 1) == r1_expected
    assert validator(raw['r5'], 5) == r5_expected
    summary = load_weapon(key, refinement=5).to_display_dict()
    assert summary['passive']['name']

    tampered = dict(raw['r1'], description='描述已被修改')
    with pytest.raises(ValueError):
        validator(tampered, 1)


def test_shovel_invalid_values_count():
    with pytest.raises(ValueError):
        validate_shovel({'values': ['48%', '12%'], 'description': ''}, 1)


# ---------------------------------------------------------------------------
# 2. 镇山之钉 mountainbracingbolt
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('rank,bonus', [(1, 12.0), (2, 15.0), (3, 18.0), (4, 21.0), (5, 24.0)])
def test_mountainbracingbolt_permanent_and_other_skill_bonus(rank, bonus):
    party = [_member(XIANGLING, 'mountainbracingbolt', refinement=rank), _member(BENNETT, 'favoniussword')]
    skill_hit = _skill_hit(XIANGLING, damage_type='skill', element='pyro', multiplier=100.0)
    normal_hit = _skill_hit(XIANGLING, damage_type='normal', element='none', multiplier=100.0)

    # 无队友战技时：战技吃到常驻加成，普攻不吃（用独立算式计算期望伤害）
    req_base = ActionRequest(party=party, action=skill_hit)
    base_skill = calculate_action(req_base)
    base_normal = calculate_action(ActionRequest(party=party, action=normal_hit))
    stats = resolve_combat_stats(party[0].character, party[0].buffs, weapon=party[0].weapon).stats
    char_lvl = party[0].character.level
    enemy_lvl = req_base.enemy.level
    def_mult = (char_lvl + 100) / (char_lvl + enemy_lvl + 200)
    res_mult = 0.9  # 默认 10% 抗性
    crit_mult = 1 + stats['crit_damage']  # full_crit 使暴击率为 100%
    expected_normal = stats['attack'] * 1.0 * def_mult * res_mult * crit_mult
    expected_skill = expected_normal * (1 + bonus / 100)
    assert base_skill.damages[0].expected == pytest.approx(expected_skill)
    assert base_normal.damages[0].expected == pytest.approx(expected_normal)

    # 装备者自己施放战技不触发额外加成
    req_self = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        cast_type='skill',
        action=skill_hit,
    )
    before_dump = req_self.model_dump()
    res_self = calculate_action(req_self)
    assert req_self.model_dump() == before_dump  # 输入不被修改
    after_self = apply_action_result(req_self, res_self)
    assert not after_self.equipment_states.get(XIANGLING.character_id) or not after_self.equipment_states[XIANGLING.character_id].effect(BOLT_SOURCE).active

    # 队友施放战技（装备者在后台）：触发额外加成
    req_other = ActionRequest(
        party=after_self.party,
        active_index=1,
        caster_index=1,
        cast_type='skill',
        action=_skill_hit(BENNETT, damage_type='skill', element='pyro'),
        equipment_states=after_self.equipment_states,
    )
    res_other = calculate_action(req_other)
    after_other = apply_action_result(req_other, res_other)
    assert after_other.equipment_states[XIANGLING.character_id].effect(BOLT_SOURCE).active

    boosted_skill = calculate_action(
        ActionRequest(
            party=after_other.party,
            action=skill_hit,
            equipment_states=after_other.equipment_states,
        )
    )
    # 独立算式验证：total_damage_bonus 从 bonus% 变为 2 * bonus%
    ratio = boosted_skill.damages[0].expected / base_skill.damages[0].expected
    assert ratio == pytest.approx((1 + 2 * bonus / 100) / (1 + bonus / 100))

    # 再次队友施放只刷新不叠层
    req_other_2 = ActionRequest(
        party=after_other.party,
        active_index=1,
        caster_index=1,
        cast_type='skill',
        action=_skill_hit(BENNETT, damage_type='skill', element='pyro'),
        equipment_states=after_other.equipment_states,
    )
    after_other_2 = apply_action_result(req_other_2, calculate_action(req_other_2))
    boosted_again = calculate_action(
        ActionRequest(
            party=after_other_2.party,
            action=skill_hit,
            equipment_states=after_other_2.equipment_states,
        )
    )
    assert boosted_again.damages[0].expected == pytest.approx(boosted_skill.damages[0].expected)

    # 到期后恢复只有常驻加成
    expired = expire_mountain_bracing_bolt(after_other_2, XIANGLING.character_id)
    assert not expired.equipment_states[XIANGLING.character_id].effect(BOLT_SOURCE).active
    after_expiry = calculate_action(
        ActionRequest(
            party=expired.party,
            action=skill_hit,
            equipment_states=expired.equipment_states,
        )
    )
    assert after_expiry.damages[0].expected == pytest.approx(base_skill.damages[0].expected)


def test_mountainbracingbolt_multi_holder_isolation():
    party = [
        _member(XIANGLING, 'mountainbracingbolt', refinement=5),
        _member(YUNJIN, 'mountainbracingbolt', refinement=1),
        _member(BENNETT, 'favoniussword'),
    ]
    # 香菱在场施放战技：云堇在后台获得加成，香菱自己不获得
    req = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        cast_type='skill',
        action=_skill_hit(XIANGLING),
    )
    after = apply_action_result(req, calculate_action(req))
    assert not after.equipment_states.get(XIANGLING.character_id) or not after.equipment_states[XIANGLING.character_id].effect(BOLT_SOURCE).active
    assert after.equipment_states[YUNJIN.character_id].effect(BOLT_SOURCE).active


def test_mountainbracingbolt_battle_expiry_and_refresh():
    # 0 帧：班尼特战技 -> 香菱获得 8 秒（480 帧）加成，480 帧到期；
    # 540 帧（9s）：香菱锅巴命中时加成已过期，只有 24%；
    # 再对比 240 帧（4s）班尼特再放一次战技刷新到 720 帧，540 帧锅巴吃到 48%。
    def _run(refresh_at_240):
        steps = [ActionCommand(actor='bennett', action='skill')]
        if refresh_at_240:
            steps.extend([Wait(frames=240), ActionCommand(actor='bennett', action='skill'), Wait(frames=260), Swap(actor='xiangling'), ActionCommand(actor='xiangling', action='skill'), Wait(frames=600)])
        else:
            steps.extend([Wait(frames=500), Swap(actor='xiangling'), ActionCommand(actor='xiangling', action='skill'), Wait(frames=600)])
        return simulate_battle(
            BattleRequest(
                party=[_member(BENNETT, 'favoniussword'), _member(XIANGLING, 'mountainbracingbolt', refinement=5)],
                enemy=Enemy(level=90),
                rotations=[Rotation(steps=steps)],
            )
        )

    out_expired = _run(False)
    out_refreshed = _run(True)
    guoba_expired = [
        e for e in out_expired.logs if e.kind == 'damage' and e.actor == XIANGLING.character_id and 'guoba' in e.details.get('action', '')
    ]
    guoba_refreshed = [
        e for e in out_refreshed.logs if e.kind == 'damage' and e.actor == XIANGLING.character_id and 'guoba' in e.details.get('action', '')
    ]
    expires_unrefreshed = [
        e for e in out_expired.logs if e.kind == 'state_expire' and e.actor == XIANGLING.character_id
    ]
    expires_refreshed = [
        e for e in out_refreshed.logs if e.kind == 'state_expire' and e.actor == XIANGLING.character_id
    ]
    assert [e.frame for e in expires_unrefreshed] == [480]
    assert [e.frame for e in expires_refreshed] == [762]
    assert len(guoba_expired) == 4
    assert len(guoba_refreshed) == 4
    # 未刷新：4 段锅巴均在 480 帧到期后命中，只吃常驻 24%
    # 刷新后（282 帧刷新 -> 762 帧到期）：第 1 段（722 帧）吃 48%，第 2～4 段（822/922/1022 帧）已过期吃 24%
    assert guoba_refreshed[0].details['amount'] / guoba_expired[0].details['amount'] == pytest.approx(1.48 / 1.24)
    for i in range(1, 4):
        assert guoba_refreshed[i].details['amount'] == pytest.approx(guoba_expired[i].details['amount'])


def test_mountainbracingbolt_boundary_frame():
    # 0 帧班尼特施放战技 -> 8 秒（480 帧）窗口在 480 帧到期（state_event 同帧命中前执行到期）。
    # 锅巴第一段命中在施放战技后 138 帧（含切人 12 帧共 150 帧）：
    # wait=329 -> 479 帧命中（仍在窗口内，吃 48%）；wait=330 -> 480 帧命中（已到期，只吃 24%）。
    def _run_at(wait_frames):
        return simulate_battle(
            BattleRequest(
                party=[_member(BENNETT, 'favoniussword'), _member(XIANGLING, 'mountainbracingbolt', refinement=5)],
                enemy=Enemy(level=90),
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(actor='bennett', action='skill'),
                            Wait(frames=wait_frames),
                            Swap(actor='xiangling'),
                            ActionCommand(actor='xiangling', action='skill'),
                            Wait(frames=200),
                        ]
                    )
                ],
            )
        )

    out_479 = _run_at(299)
    out_480 = _run_at(300)
    hit_479 = next(e for e in out_479.logs if e.kind == 'damage' and e.actor == XIANGLING.character_id and 'guoba' in e.details.get('action', ''))
    hit_480 = next(e for e in out_480.logs if e.kind == 'damage' and e.actor == XIANGLING.character_id and 'guoba' in e.details.get('action', ''))
    assert hit_479.frame == 479
    assert hit_480.frame == 480
    assert hit_479.details['amount'] / hit_480.details['amount'] == pytest.approx(1.48 / 1.24)


# ---------------------------------------------------------------------------
# 3. 且住亭御咄 tamayurateinoohanashi
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('rank,atk_pct', [(1, 20.0), (2, 25.0), (3, 30.0), (4, 35.0), (5, 40.0)])
def test_tamayurateinoohanashi_skill_atk_and_off_field(rank, atk_pct):
    party = [_member(XIANGLING, 'tamayurateinoohanashi', refinement=rank), _member(BENNETT, 'favoniussword')]
    base_atk = resolve_combat_stats(party[0].character, [], weapon=party[0].weapon).stats['attack']

    # 后台施放不触发
    req_off = ActionRequest(
        party=party,
        active_index=1,
        caster_index=0,
        cast_type='skill',
        action=_skill_hit(XIANGLING),
    )
    after_off = apply_action_result(req_off, calculate_action(req_off))
    assert [b for b in after_off.party[0].buffs if hasattr(b, 'effect_id')] == []

    # 在场施放触发 atk_pct% 攻击力，持续 10 秒
    req_on = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        cast_type='skill',
        action=_skill_hit(XIANGLING),
    )
    before = req_on.model_dump()
    after_on = apply_action_result(req_on, calculate_action(req_on))
    assert req_on.model_dump() == before
    applied_on = [b for b in after_on.party[0].buffs if hasattr(b, 'effect_id')]
    assert len(applied_on) == 1
    assert applied_on[0].duration == 10
    boosted_atk = resolve_combat_stats(
        party[0].character,
        after_on.party[0].buffs,
        weapon=party[0].weapon,
    ).stats['attack']
    assert boosted_atk == pytest.approx(base_atk * (1 + atk_pct / 100))


def test_tamayurateinoohanashi_battle_snapshot_and_expiry():
    # 0 帧香菱战技获得 10s（600 帧）+40% 攻击力；40 帧香菱爆发锁面板吃到；
    # 对比不放战技直接爆发。
    def _run(use_skill):
        steps = [ActionCommand(actor='xiangling', action='skill'), ActionCommand(actor='xiangling', action='burst'), Wait(frames=400)] if use_skill else [ActionCommand(actor='xiangling', action='burst'), Wait(frames=400)]
        return simulate_battle(
            BattleRequest(
                party=[_member(XIANGLING, 'tamayurateinoohanashi', refinement=5)],
                enemy=Enemy(level=90),
                ignore_burst_energy=True,
                rotations=[Rotation(steps=steps)],
            )
        )

    with_skill = _run(True)
    no_skill = _run(False)
    pyronado_with = [
        e for e in with_skill.logs if e.kind == 'damage' and 'pyronado' in e.details.get('action', '')
    ]
    pyronado_no = [
        e for e in no_skill.logs if e.kind == 'damage' and 'pyronado' in e.details.get('action', '')
    ]
    assert len(pyronado_with) == 6
    assert len(pyronado_no) == 6
    # 香菱无额外攻击力词条，施放战技后攻击力提升 40% 且被旋火轮锁面板，全部 6 跳均为精确 1.40 倍
    for hit_with, hit_no in zip(pyronado_with, pyronado_no):
        assert hit_with.details['amount'] / hit_no.details['amount'] == pytest.approx(1.40)


# ---------------------------------------------------------------------------
# 4. 虹的行迹 footprintoftherainbow（与息燧之笛共用）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('rank,def_pct', [(1, 16.0), (2, 20.0), (3, 24.0), (4, 28.0), (5, 32.0)])
def test_footprintoftherainbow_skill_def_and_isolation_with_flute(rank, def_pct):
    party = [
        _member(YUNJIN, 'footprintoftherainbow', refinement=rank),
        _member(ALBEDO, 'fluteofezpitzal', refinement=5),
    ]
    naked_def = resolve_combat_stats(party[0].character, []).stats['defense']
    base_def = resolve_combat_stats(party[0].character, [], weapon=party[0].weapon).stats['defense']

    # 后台不触发
    req_off = ActionRequest(
        party=party,
        active_index=1,
        caster_index=0,
        cast_type='skill',
        action=_skill_hit(YUNJIN, element='geo'),
    )
    assert [b for b in apply_action_result(req_off, calculate_action(req_off)).party[0].buffs if hasattr(b, 'effect_id')] == []

    # 云堇在场施放战技 -> 获得 footprintoftherainbow 效果，且不与息燧之笛混用
    req_yj = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        cast_type='skill',
        action=_skill_hit(YUNJIN, element='geo'),
    )
    before_yj = req_yj.model_dump()
    after_yj = apply_action_result(req_yj, calculate_action(req_yj))
    assert req_yj.model_dump() == before_yj
    applied_yj = [b for b in after_yj.party[0].buffs if hasattr(b, 'effect_id')]
    assert len(applied_yj) == 1
    eff_yj = applied_yj[0]
    assert eff_yj.effect_id == 'footprintoftherainbow.def_percent'
    assert eff_yj.origin.source == 'weapon:footprintoftherainbow'
    assert eff_yj.origin.mechanism_id == 'weapon:footprintoftherainbow.skill_def'
    assert eff_yj.duration == 15

    boosted_def = resolve_combat_stats(
        party[0].character,
        after_yj.party[0].buffs,
        weapon=party[0].weapon,
    ).stats['defense']
    assert boosted_def - base_def == pytest.approx(naked_def * def_pct / 100)

    # 阿贝多在场施放战技 -> 各自独立
    req_ab = ActionRequest(
        party=after_yj.party,
        active_index=1,
        caster_index=1,
        cast_type='skill',
        action=_skill_hit(ALBEDO, element='geo'),
    )
    after_ab = apply_action_result(req_ab, calculate_action(req_ab))
    all_effects = [b.effect_id for m in after_ab.party for b in m.buffs if hasattr(b, 'effect_id')]
    assert set(all_effects) == {
        'footprintoftherainbow.def_percent',
        'fluteofezpitzal.def_percent',
    }
    assert FOOTPRINT_MECHANISMS[0]['id'] == 'weapon:footprintoftherainbow.skill_def'
    assert FLUTE_MECHANISMS[0]['id'] == 'weapon:fluteofezpitzal.skill_def'


# ---------------------------------------------------------------------------
# 5. 圣祭者的辉杖 sacrificersstaff
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('rank,atk_s,er_s', [(1, 8.0, 6.0), (2, 10.0, 7.5), (3, 12.0, 9.0), (4, 14.0, 10.5), (5, 16.0, 12.0)])
def test_sacrificersstaff_stacking_timing_and_expiry(rank, atk_s, er_s):
    party = [_member(XIANGLING, 'sacrificersstaff', refinement=rank), _member(BENNETT, 'favoniussword')]
    base_stats = resolve_combat_stats(party[0].character, [], weapon=party[0].weapon).stats
    skill_hit = _skill_hit(XIANGLING, damage_type='skill', element='pyro')

    # 未命中（hit=False）不叠层
    req_miss = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        action=skill_hit,
        hit_contexts=[HitContext(hit=False)],
    )
    after_miss = apply_action_result(req_miss, calculate_action(req_miss))
    assert not after_miss.equipment_states.get(XIANGLING.character_id) or after_miss.equipment_states[XIANGLING.character_id].effect(STAFF_SOURCE).stacks == 0

    # 普攻命中不叠层
    req_na = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        action=_skill_hit(XIANGLING, damage_type='normal', element='none'),
    )
    after_na = apply_action_result(req_na, calculate_action(req_na))
    assert not after_na.equipment_states.get(XIANGLING.character_id) or after_na.equipment_states[XIANGLING.character_id].effect(STAFF_SOURCE).stacks == 0

    # 后台战技命中第 1 次：本段不吃新层，结算后变 1 层
    req_1 = ActionRequest(
        party=party,
        active_index=1,
        caster_index=0,
        action=skill_hit,
    )
    before = req_1.model_dump()
    res_1 = calculate_action(req_1)
    assert req_1.model_dump() == before
    after_1 = apply_action_result(req_1, res_1)
    assert after_1.equipment_states[XIANGLING.character_id].effect(STAFF_SOURCE).stacks == 1
    stats_1 = resolve_member_stats(
        ActionRequest(party=after_1.party, action=skill_hit, equipment_states=after_1.equipment_states),
        0,
    )
    assert stats_1['attack'] == pytest.approx(base_stats['attack'] * (1 + atk_s / 100))
    assert stats_1['energy_recharge'] == pytest.approx(base_stats['energy_recharge'] + er_s / 100)

    # 再命中 3 次，最多叠到 3 层；每次命中本段只吃之前已有的层数（1、2、3 层）
    cur = after_1
    for prev_stacks, expected_stacks in ((1, 2), (2, 3), (3, 3)):
        req_n = ActionRequest(
            party=cur.party,
            active_index=1,
            caster_index=0,
            action=skill_hit,
            equipment_states=cur.equipment_states,
        )
        res_n = calculate_action(req_n)
        assert res_n.damages[0].expected / res_1.damages[0].expected == pytest.approx(1 + prev_stacks * atk_s / 100)
        cur = apply_action_result(req_n, res_n)
        assert cur.equipment_states[XIANGLING.character_id].effect(STAFF_SOURCE).stacks == expected_stacks

    stats_3 = resolve_member_stats(
        ActionRequest(party=cur.party, action=skill_hit, equipment_states=cur.equipment_states),
        0,
    )
    assert stats_3['attack'] == pytest.approx(base_stats['attack'] * (1 + 3 * atk_s / 100))
    assert stats_3['energy_recharge'] == pytest.approx(base_stats['energy_recharge'] + 3 * er_s / 100)

    # 到期后清零，再命中从 1 层重新叠
    expired = expire_sacrificers_staff(cur, XIANGLING.character_id)
    assert expired.equipment_states[XIANGLING.character_id].effect(STAFF_SOURCE).stacks == 0
    req_re = ActionRequest(
        party=expired.party,
        active_index=0,
        caster_index=0,
        action=skill_hit,
        equipment_states=expired.equipment_states,
    )
    after_re = apply_action_result(req_re, calculate_action(req_re))
    assert after_re.equipment_states[XIANGLING.character_id].effect(STAFF_SOURCE).stacks == 1


def test_sacrificersstaff_battle_energy_recharge_and_expiry():
    # 先放爆发消耗掉初始满能量，再放锅巴叠层与产球，验证 6 秒后到期清零，且充能效率提升确实增加了香菱获得的能量
    steps = [ActionCommand(actor='xiangling', action='burst'), ActionCommand(actor='xiangling', action='skill'), Wait(frames=900)]
    out_staff = simulate_battle(
        BattleRequest(
            party=[_member(XIANGLING, 'sacrificersstaff', refinement=5)],
            enemy=Enemy(level=90),
            rotations=[Rotation(steps=steps)],
        )
    )
    # 与同基础充能（无副属性/被动充能）对比：圣祭者的辉杖副属性为暴击率，基线充能 100%
    out_base = simulate_battle(
        BattleRequest(
            party=[_member(XIANGLING, 'deathmatch', refinement=1)],
            enemy=Enemy(level=90),
            rotations=[Rotation(steps=steps)],
        )
    )
    energy_staff = [e for e in out_staff.logs if e.kind == 'energy' and e.actor == XIANGLING.character_id]
    energy_base = [e for e in out_base.logs if e.kind == 'energy' and e.actor == XIANGLING.character_id]
    assert len(energy_staff) == 5
    assert len(energy_base) == 5
    # 同元素前台微粒基础 3.0 能量：基线充能 100%，4 颗共 4 * 3.0 = 12.0；
    # 辉杖 R5 4 颗微粒吸收时分别为 1/2/3/3 层（充能 112%/124%/136%/136%），合计 3*(1.12+1.24+1.36+1.36) = 15.24。
    assert energy_base[-1].details['after'] == pytest.approx(4 * 3.0 * 1.0)
    assert energy_staff[-1].details['after'] == pytest.approx(3.0 * (1.12 + 1.24 + 1.36 + 1.36))
    expires = [e for e in out_staff.logs if e.kind == 'state_expire' and e.details.get('key') == 'sacrificersstaff.buff']
    assert [e.frame for e in expires] == [866]


# ---------------------------------------------------------------------------
# 6. 掘金之锹 prospectorsshovel
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    'rank,ec_bonus,lc_bonus,asc_bonus',
    [(1, 48.0, 12.0, 12.0), (2, 60.0, 15.0, 15.0), (3, 72.0, 18.0, 18.0), (4, 84.0, 21.0, 21.0), (5, 96.0, 24.0, 24.0)],
)
def test_prospectorsshovel_ec_and_lunar_charged_bonuses(rank, ec_bonus, lc_bonus, asc_bonus):
    # 单人感电：对比无反应增伤的白板武器
    party_shovel = [_member(INEFFA, 'prospectorsshovel', refinement=rank), _member(XINGQIU, 'favoniussword')]
    party_plain = [_member(INEFFA, 'deathmatch', refinement=1), _member(XINGQIU, 'favoniussword')]

    req_ec_s = build_reaction_request(
        ActionRequest(party=party_shovel, action=_skill_hit(INEFFA)), Reaction.ELECTRO_CHARGED, 'electro', {INEFFA.character_id}
    )
    req_ec_p = build_reaction_request(
        ActionRequest(party=party_plain, action=_skill_hit(INEFFA)), Reaction.ELECTRO_CHARGED, 'electro', {INEFFA.character_id}
    )
    res_ec_s = calculate_reaction_damage(req_ec_s)
    res_ec_p = calculate_reaction_damage(req_ec_p)
    assert res_ec_s.expected / res_ec_p.expected == pytest.approx(1 + ec_bonus / 100)

    # 月感电（直接月感电，非满辉 moonsign_level=1）
    direct_skill = _skill_hit(INEFFA, damage_type='skill', element='electro', multiplier=100.0)
    direct_skill = direct_skill.model_copy(update={'reaction_damage': Reaction.LUNAR_CHARGED})
    sim_nascent = ActionRequest(
        party=party_shovel,
        action=_skill_hit(INEFFA),
    )
    sim_nascent_plain = ActionRequest(
        party=party_plain,
        action=_skill_hit(INEFFA),
    )
    req_lc_1 = build_reaction_request(
        sim_nascent, Reaction.LUNAR_CHARGED, 'electro', {INEFFA.character_id}, origin='direct', coefficient=1.0, skill=direct_skill
    )
    req_lc_1_p = build_reaction_request(
        sim_nascent_plain, Reaction.LUNAR_CHARGED, 'electro', {INEFFA.character_id}, origin='direct', coefficient=1.0, skill=direct_skill
    )
    # 注意直接月感电吃攻击力面板，因此这里直接检查 contributor.modifiers 里的月感电 damage_bonus
    assert sum(m.damage_bonus for m in req_lc_1.contributors[0].modifiers if Reaction.LUNAR_CHARGED in m.reactions) == pytest.approx(lc_bonus / 100)
    assert sum(m.damage_bonus for m in req_lc_1_p.contributors[0].modifiers if Reaction.LUNAR_CHARGED in m.reactions) == pytest.approx(0.0)

    # 满辉 moonsign_level=2（伊涅芙 + 爱诺）：反应月感电，且不污染队友（行秋）的贡献份额
    party_asc = [
        _member(INEFFA, 'prospectorsshovel', refinement=rank),
        _member(XINGQIU, 'favoniussword'),
        _member(AINO, 'favoniusgreatsword'),
    ]
    sim_asc = ActionRequest(
        party=party_asc,
        action=_skill_hit(INEFFA),
    )
    before = sim_asc.model_dump()
    req_lc_2 = build_reaction_request(
        sim_asc, Reaction.LUNAR_CHARGED, 'electro', {INEFFA.character_id, XINGQIU.character_id}
    )
    assert sim_asc.model_dump() == before
    by_owner = {c.source_id: c for c in req_lc_2.contributors}
    assert sum(m.damage_bonus for m in by_owner[INEFFA.character_id].modifiers if Reaction.LUNAR_CHARGED in m.reactions) == pytest.approx((lc_bonus + asc_bonus) / 100)
    assert sum(m.damage_bonus for m in by_owner[XINGQIU.character_id].modifiers if Reaction.LUNAR_CHARGED in m.reactions) == pytest.approx(0.0)

    # 通过 prepare_reaction_damage 结算同样保持精确倍率
    prepared = prepare_reaction_damage(sim_asc, req_lc_2).result
    ineffa_c = next(c for c in prepared.contributions if c.source_id == INEFFA.character_id)
    assert ineffa_c.modifiers['damage_bonus'] == pytest.approx((lc_bonus + asc_bonus) / 100)


def test_prospectorsshovel_battle_ec_increase():
    def _run(weapon_key):
        return simulate_battle(
            BattleRequest(
                party=[
                    _member(RAIDENSHOGUN, weapon_key, refinement=5),
                    _member(XINGQIU, 'favoniussword', refinement=5),
                ],
                enemy=Enemy(level=90),
                rotations=[Rotation(steps=[Swap(actor='xingqiu'), ActionCommand(actor='xingqiu', action='burst'), Swap(actor='raidenshogun'), ActionCommand(actor='raidenshogun', action='skill'), ActionCommand(actor='raidenshogun', action='normal'), ActionCommand(actor='raidenshogun', action='normal'), Wait(frames=120)])],
                            )
        )

    out_shovel = _run('prospectorsshovel')
    out_plain = _run('thecatch')
    ec_shovel = [e for e in out_shovel.logs if e.kind == 'damage' and e.details.get('reaction') == 'electro_charged']
    ec_plain = [e for e in out_plain.logs if e.kind == 'damage' and e.details.get('reaction') == 'electro_charged']
    assert len(ec_shovel) == 3
    assert len(ec_plain) == 3
    # 仅第 1 次感电由装备者雷电将军触发（吃 1.96 倍），第 2、3 次由行秋触发（不吃加成，1.0 倍）
    assert [e.actor for e in ec_shovel] == [RAIDENSHOGUN.character_id, XINGQIU.character_id, XINGQIU.character_id]
    assert ec_shovel[0].details['amount'] / ec_plain[0].details['amount'] == pytest.approx(1.96)
    assert ec_shovel[1].details['amount'] / ec_plain[1].details['amount'] == pytest.approx(1.0)
    assert ec_shovel[2].details['amount'] / ec_plain[2].details['amount'] == pytest.approx(1.0)
