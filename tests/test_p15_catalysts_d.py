"""P15 法器第三批 B（天光的纺琴、霜辰、群王局戏、寸心余响、凝雪沉心）单元测试。"""
import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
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
    ALYOSHA,
    CITLALI,
    DORI,
    FISCHL,
    KAEYA,
    LISA,
    MONA,
    NAHIDA,
    ODETTE,
    PRUNE,
    SUCROSE,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.clash_of_kings.mechanics import expire_clash_of_kings
from gi_simulator.equipment.weapons.dawning_frost.mechanics import expire_dawning_frost
from gi_simulator.equipment.weapons.echoes_of_the_heart.mechanics import expire_echoes_of_the_heart
from gi_simulator.equipment.weapons.etherlight_spindle_lute.mechanics import (
    expire_etherlight_spindle_lute,
)
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild


def _member(identity, weapon_key=None, refinement=1):
    weapon = load_weapon(weapon_key, refinement=refinement) if weapon_key else None
    return PartyMember(character=load_character(identity.key), weapon=weapon)


def _battle_member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
    )


def _damage_logs(res, *, actor=None, skill_contains=None):
    logs = [e for e in res.logs if e.kind == 'damage']
    if actor is not None:
        logs = [e for e in logs if e.actor == actor]
    if skill_contains is not None:
        logs = [e for e in logs if skill_contains in e.details.get('skill', '')]
    return logs


def _expire_logs(res, key):
    return [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == key]


def _base_attack(member):
    base = member.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    if member.weapon is not None:
        base += resolve_weapon_properties(member.weapon)[1]
    return base


def _stellar_modifiers(req, index):
    mods = []
    for buff in collect_member_buffs(req, index):
        mods.extend(buff.reaction_modifiers)
    return mods


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('etherlightspindlelute', [100.0], [200.0]),
        ('dawningfrost', [72.0, 48.0], [144.0, 96.0]),
        ('clashofkings', [20.0, 100.0], [40.0, 200.0]),
        ('echoesoftheheart', [60.0, 16.0], [120.0, 32.0]),
        ('wintersheavyheart', [24.0, 4.8, 20.0, 6.0], [48.0, 9.6, 40.0, 12.0]),
    ],
)
def test_refinement_parameters_and_mechanisms(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    mechanisms = resolve(reg.mechanisms_loader)
    record, *_ = read_weapon_data(key)
    ranks = [validator(record[f'r{r}'], r) for r in range(1, 6)]
    assert ranks[0] == pytest.approx(r1_expected)
    assert ranks[4] == pytest.approx(r5_expected)
    summary = summary_builder(ranks[0])
    assert isinstance(summary, dict) and summary
    for item in mechanisms:
        assert callable(resolve(item['implementation']))


# ---------------------------------------------------------------------------
# 1. 天光的纺琴 etherlightspindlelute
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'expected_em'), [(1, 100.0), (5, 200.0)])
def test_etherlight_spindle_lute_r1_and_r5(refinement, expected_em):
    req = ActionRequest(
        party=[_member(NAHIDA, 'etherlightspindlelute', refinement=refinement)],
        active_index=0,
        action=Skill(name='所闻遍计', damage_type='skill', multiplier=100.0, element=Element.DENDRO),
        cast_type='skill',
    )
    base_em = resolve_member_stats(req, 0)['elemental_mastery']
    res = calculate_action(req)
    after = apply_action_result(req, res)
    assert resolve_member_stats(after, 0)['elemental_mastery'] == pytest.approx(base_em + expected_em)

    expired = expire_etherlight_spindle_lute(after, NAHIDA.character_id)
    assert resolve_member_stats(expired, 0)['elemental_mastery'] == pytest.approx(base_em)


def test_etherlight_spindle_lute_conditions_off_field_and_non_skill():
    party = [_member(NAHIDA, 'etherlightspindlelute', refinement=1), _member(LISA, 'dawningfrost', refinement=1)]
    dummy = Skill(name='t', damage_type='normal', multiplier=100.0, element=Element.DENDRO)
    base_em = resolve_member_stats(ActionRequest(party=party, active_index=0, action=dummy), 0)['elemental_mastery']

    # 后台施放战技不触发
    res_off = calculate_action(ActionRequest(
        party=party,
        caster_index=0,
        active_index=1,
        action=Skill(name='所闻遍计', damage_type='skill', multiplier=100.0, element=Element.DENDRO),
        cast_type='skill',
    ))
    after_off = apply_action_result(ActionRequest(party=party, active_index=1, action=dummy), res_off)
    assert resolve_member_stats(after_off, 0)['elemental_mastery'] == pytest.approx(base_em)

    # 施放元素爆发不触发
    res_burst = calculate_action(ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=Skill(name='心景幻成', damage_type='burst', multiplier=100.0, element=Element.DENDRO),
        cast_type='burst',
    ))
    after_burst = apply_action_result(ActionRequest(party=party, active_index=0, action=dummy), res_burst)
    assert resolve_member_stats(after_burst, 0)['elemental_mastery'] == pytest.approx(base_em)


def test_etherlight_spindle_lute_expiry_boundary_and_refresh():
    # 第 0 帧施放 skill，第 1200 帧仍生效，第 1201 帧失效
    res = simulate_battle(BattleRequest(
        party=[_battle_member(NAHIDA, 'etherlightspindlelute', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=NAHIDA.key, action='skill'),
            Wait(frames=1201),
        ])],
    ))
    expires = _expire_logs(res, 'etherlightspindlelute.em')
    assert len(expires) == 1
    assert expires[0].frame == 1201

    # 刷新测试：第 0 帧 skill（32 帧动作），Wait(600) 到第 632 帧再 skill，则第 632 + 1201 = 1833 帧失效
    res_refresh = simulate_battle(BattleRequest(
        party=[_battle_member(NAHIDA, 'etherlightspindlelute', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=NAHIDA.key, action='skill'),
            Wait(frames=600),
            ActionCommand(actor=NAHIDA.key, action='skill'),
            Wait(frames=1201),
        ])],
    ))
    expires_refresh = _expire_logs(res_refresh, 'etherlightspindlelute.em')
    assert len(expires_refresh) == 1
    assert expires_refresh[0].frame == 1833


# ---------------------------------------------------------------------------
# 2. 霜辰 dawningfrost
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'ca_em', 'skill_em'), [(1, 72.0, 48.0), (5, 144.0, 96.0)])
def test_dawning_frost_r1_and_r5_independent_stacks(refinement, ca_em, skill_em):
    req = ActionRequest(
        party=[_member(LISA, 'dawningfrost', refinement=refinement)],
        active_index=0,
        action=Skill(name='重击', damage_type='charged', multiplier=100.0, element=Element.ELECTRO),
        hit_contexts=[HitContext(hit=True)],
    )
    base_em = resolve_member_stats(req, 0)['elemental_mastery']

    # 重击命中：本次命中不吃，之后获得 ca_em
    res_ca = calculate_action(req)
    after_ca = apply_action_result(req, res_ca)
    assert resolve_member_stats(after_ca, 0)['elemental_mastery'] == pytest.approx(base_em + ca_em)

    # 战技命中：独立叠加 skill_em
    req_skill = after_ca.model_copy(update={
        'action': Skill(name='苍雷', damage_type='skill', multiplier=100.0, element=Element.ELECTRO),
        'hit_contexts': [HitContext(hit=True)],
    })
    res_skill = calculate_action(req_skill)
    after_both = apply_action_result(req_skill, res_skill)
    assert resolve_member_stats(after_both, 0)['elemental_mastery'] == pytest.approx(base_em + ca_em + skill_em)

    # 分别过期
    after_ca_exp = expire_dawning_frost(after_both, LISA.character_id, 'ca')
    assert resolve_member_stats(after_ca_exp, 0)['elemental_mastery'] == pytest.approx(base_em + skill_em)
    after_all_exp = expire_dawning_frost(after_ca_exp, LISA.character_id, 'skill')
    assert resolve_member_stats(after_all_exp, 0)['elemental_mastery'] == pytest.approx(base_em)


def test_dawning_frost_conditions_off_field_miss_and_normal():
    party = [_member(LISA, 'dawningfrost', refinement=1), _member(NAHIDA, 'etherlightspindlelute', refinement=1)]
    dummy_skill = Skill(name='t', damage_type='normal', multiplier=100.0, element=Element.ELECTRO)
    base_em = resolve_member_stats(ActionRequest(party=party, active_index=0, action=dummy_skill), 0)['elemental_mastery']

    # 后台战技命中不触发
    res_off = calculate_action(ActionRequest(
        party=party,
        caster_index=0,
        active_index=1,
        action=Skill(name='苍雷', damage_type='skill', multiplier=100.0, element=Element.ELECTRO),
        hit_contexts=[HitContext(hit=True)],
    ))
    after_off = apply_action_result(ActionRequest(party=party, active_index=1, action=dummy_skill), res_off)
    assert resolve_member_stats(after_off, 0)['elemental_mastery'] == pytest.approx(base_em)

    # 普攻命中不触发
    res_na = calculate_action(ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=Skill(name='指尖雷暴', damage_type='normal', multiplier=100.0, element=Element.ELECTRO),
        hit_contexts=[HitContext(hit=True)],
    ))
    after_na = apply_action_result(ActionRequest(party=party, active_index=0, action=dummy_skill), res_na)
    assert resolve_member_stats(after_na, 0)['elemental_mastery'] == pytest.approx(base_em)

    # 未命中不触发
    res_miss = calculate_action(ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=Skill(name='重击', damage_type='charged', multiplier=100.0, element=Element.ELECTRO),
        hit_contexts=[HitContext(hit=False)],
    ))
    after_miss = apply_action_result(ActionRequest(party=party, active_index=0, action=dummy_skill), res_miss)
    assert resolve_member_stats(after_miss, 0)['elemental_mastery'] == pytest.approx(base_em)


def test_dawning_frost_expiry_boundary_in_battle():
    # 丽莎 skill 点按命中，10 秒 = 600 帧后在第 hit_frame + 601 帧失效
    res = simulate_battle(BattleRequest(
        party=[_battle_member(LISA, 'dawningfrost', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=LISA.key, action='skill'),
            Wait(frames=650),
        ])],
    ))
    skill_expires = _expire_logs(res, 'dawningfrost.skill')
    assert len(skill_expires) == 1
    hit_frame = _damage_logs(res, actor=LISA.character_id)[0].frame
    assert skill_expires[0].frame == hit_frame + 601


# ---------------------------------------------------------------------------
# 3. 群王局戏 clashofkings
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_pct', 'em_bonus'), [(1, 20.0, 100.0), (5, 40.0, 200.0)])
def test_clash_of_kings_r1_and_r5_and_single_extension(refinement, atk_pct, em_bonus):
    req = ActionRequest(
        party=[_member(LISA, 'clashofkings', refinement=refinement)],
        active_index=0,
        action=Skill(name='苍雷', damage_type='skill', multiplier=100.0, element=Element.ELECTRO),
        cast_type='skill',
    )
    base_stats = resolve_member_stats(req, 0)
    base_atk = _base_attack(req.party[0])
    res_cast = calculate_action(req)
    after_cast = apply_action_result(req, res_cast)
    buffed_stats = resolve_member_stats(after_cast, 0)

    expected_atk = base_stats['attack'] + base_atk * (atk_pct / 100.0)
    assert buffed_stats['attack'] == pytest.approx(expected_atk)
    assert buffed_stats['elemental_mastery'] == pytest.approx(base_stats['elemental_mastery'] + em_bonus)

    # 重击命中触发一次延长，消耗可延长标记
    req_ca = after_cast.model_copy(update={
        'action': Skill(name='重击', damage_type='charged', multiplier=100.0, element=Element.ELECTRO),
        'hit_contexts': [HitContext(hit=True)],
    })
    res_ca = calculate_action(req_ca)
    assert any(e.key == 'clashofkings.buff' and e.operation == 'extend' for e in res_ca.state_events)
    after_ca = apply_action_result(req_ca, res_ca)

    # 再次重击命中不能二次延长
    res_ca2 = calculate_action(after_ca.model_copy(update={
        'action': Skill(name='重击', damage_type='charged', multiplier=100.0, element=Element.ELECTRO),
        'hit_contexts': [HitContext(hit=True)],
    }))
    assert not any(e.key == 'clashofkings.buff' and e.operation == 'extend' for e in res_ca2.state_events)

    # 到期失效
    expired = expire_clash_of_kings(after_ca, LISA.character_id, 'buff')
    assert resolve_member_stats(expired, 0)['attack'] == pytest.approx(base_stats['attack'])
    assert resolve_member_stats(expired, 0)['elemental_mastery'] == pytest.approx(base_stats['elemental_mastery'])


def test_clash_of_kings_battle_extension_and_cooldown_boundaries():
    # 不延长时：第 0 帧施放 skill，第 361 帧 buff 失效，第 721 帧 icd 结束
    res_no_ext = simulate_battle(BattleRequest(
        party=[_battle_member(LISA, 'clashofkings', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=LISA.key, action='skill'),
            Wait(frames=750),
        ])],
    ))
    assert [e.frame for e in _expire_logs(res_no_ext, 'clashofkings.buff')] == [361]
    assert [e.frame for e in _expire_logs(res_no_ext, 'clashofkings.icd')] == [721]

    # 延长时：第 0 帧 skill 后接一次重击，buff 延至第 721 帧失效
    res_ext = simulate_battle(BattleRequest(
        party=[_battle_member(LISA, 'clashofkings', refinement=1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=LISA.key, action='skill'),
            ActionCommand(actor=LISA.key, action='charged_attack'),
            Wait(frames=750),
        ])],
    ))
    assert [e.frame for e in _expire_logs(res_ext, 'clashofkings.buff')] == [721]


# ---------------------------------------------------------------------------
# 4. 寸心余响 echoesoftheheart
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'em_bonus', 'stellar_bonus'), [(1, 60.0, 16.0), (5, 120.0, 32.0)])
def test_echoes_of_the_heart_r1_and_r5_off_field_and_stellar(refinement, em_bonus, stellar_bonus):
    party = [_member(PRUNE, 'echoesoftheheart', refinement=refinement), _member(LISA, 'dawningfrost', refinement=1)]
    dummy = Skill(name='t', damage_type='normal', multiplier=100.0, element=Element.ELECTRO)
    req0 = ActionRequest(party=party, active_index=1, action=dummy)  # 布伦妮在后台
    base_em = resolve_member_stats(req0, 0)['elemental_mastery']

    # 后台触发普通反应（超导）：仅激活精通，不激活星烁增伤
    ev_sc = ReactionEvent(source_id=PRUNE.character_id, reaction=Reaction.SUPERCONDUCT, elements=(Element.CRYO, Element.ELECTRO))
    after_sc = apply_action_result(req0, record_combat_events(req0, [ev_sc]))
    assert resolve_member_stats(after_sc, 0)['elemental_mastery'] == pytest.approx(base_em + em_bonus)
    assert _stellar_modifiers(after_sc, 0) == []

    # 后台触发星超导：激活星烁反应伤害加成（同时刷新精通）
    ev_stellar = ReactionEvent(source_id=PRUNE.character_id, reaction=Reaction.STELLAR_CONDUCT, elements=(Element.CRYO, Element.ELECTRO))
    after_stellar = apply_action_result(after_sc, record_combat_events(after_sc, [ev_stellar]))
    assert resolve_member_stats(after_stellar, 0)['elemental_mastery'] == pytest.approx(base_em + em_bonus)
    mods = _stellar_modifiers(after_stellar, 0)
    assert len(mods) == 1
    assert mods[0].reactions == {Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL}
    assert mods[0].damage_bonus == pytest.approx(stellar_bonus / 100.0)

    # 燃烧持续反应（ongoing=True）和队友触发不激活
    after_exp = expire_echoes_of_the_heart(
        expire_echoes_of_the_heart(after_stellar, PRUNE.character_id, 'em'),
        PRUNE.character_id,
        'stellar',
    )
    assert resolve_member_stats(after_exp, 0)['elemental_mastery'] == pytest.approx(base_em)
    after_ignored = apply_action_result(after_exp, record_combat_events(after_exp, [
        ReactionEvent(source_id=PRUNE.character_id, reaction=Reaction.BURNING, elements=(Element.PYRO, Element.DENDRO), ongoing=True),
        ReactionEvent(source_id=LISA.character_id, reaction=Reaction.STELLAR_CONDUCT, elements=(Element.CRYO, Element.ELECTRO)),
    ]))
    assert resolve_member_stats(after_ignored, 0)['elemental_mastery'] == pytest.approx(base_em)
    assert _stellar_modifiers(after_ignored, 0) == []


def test_echoes_of_the_heart_expiry_boundary_in_battle():
    # 队伍含欧黛特/阿廖沙（开启星烁），凯亚战技挂冰，布伦妮战技触发星扩散，验证 720 帧后（触发帧 + 721）过期
    res = simulate_battle(BattleRequest(
        party=[
            _battle_member(KAEYA, 'favoniussword', refinement=1),
            _battle_member(PRUNE, 'echoesoftheheart', refinement=1),
            _battle_member(ALYOSHA, 'favoniuslance', refinement=1),
            _battle_member(ODETTE, 'favoniussword', refinement=1),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(actor=KAEYA.key, action='skill'),
            Swap(actor=PRUNE.key),
            ActionCommand(actor=PRUNE.key, action='skill'),
            Wait(frames=800),
        ])],
    ))
    em_expires = _expire_logs(res, 'echoesoftheheart.em')
    stellar_expires = _expire_logs(res, 'echoesoftheheart.stellar')
    assert len(em_expires) == 1
    assert len(stellar_expires) == 1
    assert stellar_expires[0].frame == em_expires[0].frame
    reaction_frame = next(e.frame for e in res.logs if e.kind == 'reaction' and e.actor == PRUNE.character_id)
    assert em_expires[0].frame == reaction_frame + 721


# ---------------------------------------------------------------------------
# 5. 凝雪沉心 wintersheavyheart
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('refinement', 'cryo_em', 'electro_atk', 'rad_em', 'rad_stellar'),
    [(1, 24.0, 4.8, 20.0, 6.0), (5, 48.0, 9.6, 40.0, 12.0)],
)
def test_winters_heavy_heart_r1_and_r5_normal_and_radiance(refinement, cryo_em, electro_atk, rad_em, rad_stellar):
    # 1 冰（茜特菈莉）+ 2 雷（丽莎、菲谢尔）+ 1 水（莫娜）
    party = [
        _member(CITLALI, 'wintersheavyheart', refinement=refinement),
        _member(LISA, 'dawningfrost', refinement=1),
        _member(FISCHL, 'favoniuswarbow', refinement=1),
        _member(MONA, 'etherlightspindlelute', refinement=1),
    ]
    dummy = Skill(name='t', damage_type='normal', multiplier=100.0, element=Element.CRYO)
    no_weapon_party = [_member(CITLALI, None), *party[1:]]
    base_stats = resolve_member_stats(ActionRequest(party=no_weapon_party, active_index=0, action=dummy), 0)

    req_normal = ActionRequest(party=party, active_index=0, action=dummy)
    stats_normal = resolve_member_stats(req_normal, 0)
    base_atk = _base_attack(party[0])

    req_rad = ActionRequest(
        party=party,
        active_index=0,
        action=dummy,
        radiance={CITLALI.character_id: Reaction.STELLAR_CONDUCT},
    )
    stats_rad = resolve_member_stats(req_rad, 0)

    expected_normal_em = base_stats['elemental_mastery'] + cryo_em * 1
    expected_rad_em = base_stats['elemental_mastery'] + rad_em * 3
    assert stats_normal['elemental_mastery'] == pytest.approx(expected_normal_em)
    assert stats_rad['elemental_mastery'] == pytest.approx(expected_rad_em)
    assert stats_normal['attack'] - stats_rad['attack'] == pytest.approx(
        base_atk * (electro_atk * 2 / 100.0)
    )
    assert _stellar_modifiers(req_normal, 0) == []
    mods_rad = _stellar_modifiers(req_rad, 0)
    assert len(mods_rad) == 1
    assert mods_rad[0].reactions == {Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL}
    assert mods_rad[0].damage_bonus == pytest.approx(rad_stellar * 3 / 100.0)

    # 队友不吃该武器增益
    assert _stellar_modifiers(req_rad, 1) == []


def test_winters_heavy_heart_party_count_cap_and_zero():
    # 0 冰 0 雷：砂糖装备，队友莫娜，加成为 0
    party_zero = [_member(SUCROSE, 'wintersheavyheart', refinement=1), _member(MONA, 'etherlightspindlelute', refinement=1)]
    dummy = Skill(name='t', damage_type='normal', multiplier=100.0, element=Element.ANEMO)
    stats_zero = resolve_member_stats(ActionRequest(party=party_zero, active_index=0, action=dummy), 0)
    req_zero_rad = ActionRequest(
        party=party_zero,
        active_index=0,
        action=dummy,
        radiance={SUCROSE.character_id: Reaction.STELLAR_SWIRL},
    )
    stats_zero_rad = resolve_member_stats(req_zero_rad, 0)
    assert stats_zero['elemental_mastery'] == pytest.approx(0.0)
    assert stats_zero_rad['elemental_mastery'] == pytest.approx(0.0)
    assert _stellar_modifiers(req_zero_rad, 0) == []

    # 3 雷（丽莎、菲谢尔、多莉）+ 0 冰：atk + 4.8% * 3 = +14.4%
    party_3e = [
        _member(LISA, 'wintersheavyheart', refinement=1),
        _member(FISCHL, 'favoniuswarbow', refinement=1),
        _member(DORI, 'favoniusgreatsword', refinement=1),
        _member(NAHIDA, 'etherlightspindlelute', refinement=1),
    ]
    party_3e_base = [
        _member(LISA, 'dawningfrost', refinement=1),  # 同为 42.401 基础攻、暴击伤害副属性的 4 星法器
        _member(FISCHL, 'favoniuswarbow', refinement=1),
        _member(DORI, 'favoniusgreatsword', refinement=1),
        _member(NAHIDA, 'etherlightspindlelute', refinement=1),
    ]
    stats_3e = resolve_member_stats(ActionRequest(party=party_3e, active_index=0, action=dummy), 0)
    stats_3e_base = resolve_member_stats(ActionRequest(party=party_3e_base, active_index=0, action=dummy), 0)
    base_atk_3e = _base_attack(party_3e[0])
    assert stats_3e['attack'] - stats_3e_base['attack'] == pytest.approx(base_atk_3e * (0.048 * 3))
    assert stats_3e['elemental_mastery'] == pytest.approx(stats_3e_base['elemental_mastery'])
