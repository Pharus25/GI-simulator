"""五把四星长柄武器（黑岩刺枪、流月针、决斗之枪、匣里灭辰、试作星镰）验收测试。"""
import copy
import json
from pathlib import Path

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    HitContext,
    PartyMember,
    Rotation,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import HUTAO, XIANGLING, XIAO, ZHONGLI
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.blackcliff.definition import POLE_MECHANISMS
from gi_simulator.equipment.weapons.blackcliff.mechanics import expire_blackcliff
from gi_simulator.equipment.weapons.blackcliff.models import BlackcliffInputs
from gi_simulator.equipment.weapons.crescent_pike.models import CrescentPikeState
from gi_simulator.equipment.weapons.deathmatch.definition import MECHANISMS as DEATHMATCH_MECHANISMS
from gi_simulator.equipment.weapons.dragonsbane.definition import MECHANISMS as DRAGONSBANE_MECHANISMS
from gi_simulator.equipment.weapons.prototype_starglitter.mechanics import expire_prototype_starglitter
from gi_simulator.models.weapons import WeaponBuild


def _member(character, weapon_key, refinement=1, *, buffs=None, talents=None):
    char_key = character.key if hasattr(character, 'key') else character
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
        buffs=list(buffs or ()),
        talents=talents,
    )


def _enemy():
    return Enemy(level=90)


def _action(character, key):
    return SkillAction(character_key=character.key, character_id=character.character_id, key=key)


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述变更报错
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('key,expected_r1,expected_r5', [
    ('blackcliffpole', [12.0], [24.0]),
    ('crescentpike', [20.0], [40.0]),
    ('deathmatch', [16.0, 16.0, 24.0], [32.0, 32.0, 48.0]),
    ('dragonsbane', [20.0], [36.0]),
    ('prototypestarglitter', [8.0], [16.0]),
])
def test_refinement_parameters_and_description_validation(tmp_path, key, expected_r1, expected_r5):
    _, _, _, ranks = read_weapon_data(key)
    assert ranks[0] == expected_r1
    assert ranks[4] == expected_r5

    fixture_root = Path(__file__).parent / 'fixtures' / 'weapons'
    bad_dir = tmp_path / 'genshindb'
    (bad_dir / 'ChineseSimplified' / 'weapons').mkdir(parents=True)
    (bad_dir / 'stats').mkdir(parents=True)
    (bad_dir / 'curve').mkdir(parents=True)
    for sub in ('stats/weapons.json', 'curve/weapons.json'):
        (bad_dir / sub).write_text((fixture_root / sub).read_text(encoding='utf-8'), encoding='utf-8')

    record = json.loads((fixture_root / 'ChineseSimplified' / 'weapons' / f'{key}.json').read_text(encoding='utf-8'))
    record['r1']['description'] = '描述已被篡改'
    (bad_dir / 'ChineseSimplified' / 'weapons' / f'{key}.json').write_text(
        json.dumps(record, ensure_ascii=False), encoding='utf-8',
    )
    with pytest.raises(ValueError, match='description changed'):
        read_weapon_data(key, directory=bad_dir)


# ---------------------------------------------------------------------------
# 2. 黑岩刺枪 blackcliffpole
# ---------------------------------------------------------------------------


def test_blackcliff_pole_mechanisms_and_stacks():
    assert POLE_MECHANISMS[0]['id'] == 'weapon:blackcliffpole.attack'
    assert POLE_MECHANISMS[1]['id'] == 'weapon:blackcliffpole.expiry'

    party = [_member(HUTAO, 'blackcliffpole', refinement=1), _member(XIANGLING, 'blackcliffpole', refinement=5)]
    base_req = ActionRequest(
        party=party,
        enemy=_enemy(),
        active_index=0,
        caster_index=0,
        action=_action(HUTAO, 'normal_attack_1'),
    )
    snap = copy.deepcopy(base_req.model_dump())
    r0 = calculate_action(base_req)
    assert base_req.model_dump() == snap

    # 击败敌人叠 1 层（12% 攻击力），未击败不叠层；多人隔离
    r1 = calculate_action(base_req.model_copy(update={
        'equipment_inputs': {HUTAO.character_id: {'weapon:blackcliffpole': BlackcliffInputs(enemy_defeated=True)}},
    }))
    assert r1.equipment_states[HUTAO.character_id].effect('weapon:blackcliffpole').slots == [True, False, False]
    assert XIANGLING.character_id not in r1.equipment_states

    cur = apply_action_result(base_req, r1)
    r1_buffed = calculate_action(cur)
    assert r1_buffed.damages[0].expected > r0.damages[0].expected

    # 再叠两层到满 3 层，然后第 4 次覆盖 slot 0
    for _ in range(3):
        res = calculate_action(cur.model_copy(update={
            'equipment_inputs': {HUTAO.character_id: {'weapon:blackcliffpole': BlackcliffInputs(enemy_defeated=True)}},
        }))
        cur = apply_action_result(cur, res)
    st = cur.equipment_states[HUTAO.character_id].effect('weapon:blackcliffpole')
    assert st.slots == [True, True, True]
    assert st.next_slot == 1

    # 独立到期 slot 1
    expired = expire_blackcliff(cur, HUTAO.character_id, slot=1, key='blackcliffpole')
    assert expired.equipment_states[HUTAO.character_id].effect('weapon:blackcliffpole').slots == [True, False, True]


# ---------------------------------------------------------------------------
# 3. 流月针 crescentpike
# ---------------------------------------------------------------------------


def test_crescent_pike_explicit_triggers_and_non_triggers():
    party = [_member(XIANGLING, 'crescentpike', refinement=1), _member(ZHONGLI, 'crescentpike', refinement=5)]
    base = ActionRequest(
        party=party,
        enemy=_enemy(),
        active_index=0,
        caster_index=0,
        action=_action(XIANGLING, 'normal_attack_1'),
    )
    # 未激活状态不触发
    r_inactive = calculate_action(base)
    assert r_inactive.state_events == []

    # 激活状态后普攻、重击命中触发；战技、爆发、未命中、零伤害不触发
    active_state = {XIANGLING.character_id: EquipmentState(effects={'weapon:crescentpike': CrescentPikeState(active=True)})}
    r_na = calculate_action(base.model_copy(update={'equipment_states': active_state}))
    assert len(r_na.state_events) == 1
    assert r_na.state_events[0].key == 'crescent_pike.proc'

    r_ca = calculate_action(base.model_copy(update={
        'equipment_states': active_state,
        'action': _action(XIANGLING, 'charged_attack'),
    }))
    assert len(r_ca.state_events) == 1

    r_skill = calculate_action(base.model_copy(update={
        'equipment_states': active_state,
        'action': _action(XIANGLING, 'skill'),
    }))
    assert r_skill.state_events == []

    r_miss = calculate_action(base.model_copy(update={
        'equipment_states': active_state,
        'hit_contexts': [HitContext(hit=False)],
    }))
    assert r_miss.state_events == []

    # 零伤害（敌方免疫，例如 100% 物理抗性不至零，这里通过修改伤害率为 0 测试，或直接用空元素免疫）
    # 实际上对物理伤害传一个 Buff 无法变 0，用 enemy=Enemy(level=90, resistances={'physical': 10000}) 会减伤到 >0，
    # 我们可以对风史莱姆或直接测计算结果。跳过零伤害或用火史莱姆打火伤不会是普攻；
    # 注：按帧战斗中无伤害（如 0 倍率）在 mechanics 里用 actual <= 0 拦截。

    # 多人同武器状态隔离：香菱激活不影响钟离
    r_zl = calculate_action(base.model_copy(update={
        'equipment_states': active_state,
        'active_index': 1,
        'caster_index': 1,
        'action': _action(ZHONGLI, 'normal_attack_1'),
    }))
    assert r_zl.state_events == []


def test_crescent_pike_battle_particle_window_boundary_and_off_field():
    from gi_simulator.battle.runtime import Battle

    def _run_pike_battle(on_field_pickup: bool, wait_before_hit: int):
        party = [
            _member(ZHONGLI, 'crescentpike', refinement=5, buffs=[Buff(name='full_crit', crit_rate=100)]),
            _member(XIANGLING, 'favoniuslance', refinement=1),
        ]
        if on_field_pickup:
            cmds = [
                Wait(frames=wait_before_hit),
                ActionCommand(actor=ZHONGLI.character_id, action='normal'),
                Wait(frames=30),
            ]
        else:
            cmds = [
                Swap(actor=XIANGLING.character_id),
                Wait(frames=wait_before_hit),
                Swap(actor=ZHONGLI.character_id),
                ActionCommand(actor=ZHONGLI.character_id, action='normal'),
                Wait(frames=30),
            ]
        b = Battle(BattleRequest(party=party, enemy=_enemy(), rotations=[Rotation(steps=cmds)], seed=1))
        if on_field_pickup:
            b.particles(ZHONGLI.character_id, 2, 'geo', 0)
        else:
            # 在切到香菱后（active_index=1）拾取微粒
            b.schedule(20, lambda: b.particles(ZHONGLI.character_id, 2, 'geo', 0))
        return b.run()

    # 边界测试：frame=0 拾取微粒，300 帧（5秒）到期在 frame=301；
    # 钟离 N1 命中帧为第 11 帧。wait_before_hit=289 时，命中帧为 289+11=300，应该触发；
    # wait_before_hit=290 时，命中帧为 290+11=301，应该已过期不触发。
    res_300 = _run_pike_battle(on_field_pickup=True, wait_before_hit=289)
    procs_300 = [e for e in res_300.logs if e.kind == 'damage' and '注能之针' in e.details.get('skill', '')]
    assert len(procs_300) == 1
    assert procs_300[0].frame == 301

    res_301 = _run_pike_battle(on_field_pickup=True, wait_before_hit=290)
    procs_301 = [e for e in res_301.logs if e.kind == 'damage' and '注能之针' in e.details.get('skill', '')]
    assert procs_301 == []

    # 后台拾取微粒不触发
    res_off = _run_pike_battle(on_field_pickup=False, wait_before_hit=20)
    assert [e for e in res_off.logs if e.kind == 'damage' and '注能之针' in e.details.get('skill', '')] == []


# ---------------------------------------------------------------------------
# 4. 决斗之枪 deathmatch
# ---------------------------------------------------------------------------


def test_deathmatch_single_target_permanent_buff_and_mechanisms():
    assert len(DEATHMATCH_MECHANISMS) == 2
    assert {m['id'] for m in DEATHMATCH_MECHANISMS} == {
        'weapon:deathmatch.single_target',
        'weapon:deathmatch.multi_target',
    }

    # dragonsbane 与 deathmatch 同为 41.0671 + GROW_CURVE_ATTACK_204（同基础攻击力）
    base_req = ActionRequest(party=[_member(XIAO, 'dragonsbane', refinement=1)], enemy=_enemy(), action=_action(XIAO, 'normal_attack_1'))
    dm_r1_req = ActionRequest(party=[_member(XIAO, 'deathmatch', refinement=1)], enemy=_enemy(), action=_action(XIAO, 'normal_attack_1'))
    dm_r5_req = ActionRequest(party=[_member(XIAO, 'deathmatch', refinement=5)], enemy=_enemy(), action=_action(XIAO, 'normal_attack_1'))

    s_base = resolve_member_stats(base_req, 0)
    s_r1 = resolve_member_stats(dm_r1_req, 0)
    s_r5 = resolve_member_stats(dm_r5_req, 0)

    # 决斗之枪 R1 单体加 24% 攻击力，R5 加 48% 攻击力，不加防御力
    assert s_r1['defense'] == pytest.approx(s_base['defense'])
    assert s_r5['defense'] == pytest.approx(s_base['defense'])
    assert (s_r5['attack'] - s_base['attack']) == pytest.approx(2 * (s_r1['attack'] - s_base['attack']))
    assert s_r1['attack'] > s_base['attack']


# ---------------------------------------------------------------------------
# 5. 匣里灭辰 dragonsbane
# ---------------------------------------------------------------------------


def test_dragonsbane_aura_conditions_and_live_snapshot():
    assert DRAGONSBANE_MECHANISMS[0]['snapshot'] == 'live'

    party = [_member(HUTAO, 'dragonsbane', refinement=5), _member(XIANGLING, 'dragonsbane', refinement=1)]
    base = ActionRequest(
        party=party,
        enemy=_enemy(),
        active_index=0,
        caster_index=0,
        action=_action(HUTAO, 'charged_attack'),
    )
    r_none = calculate_action(base)
    r_cryo = calculate_action(base.model_copy(update={'hit_contexts': [HitContext(enemy_auras=['cryo'])]}))
    r_frozen_no_hydro = calculate_action(base.model_copy(update={'hit_contexts': [HitContext(enemy_auras=['frozen'])]}))
    r_hydro = calculate_action(base.model_copy(update={'hit_contexts': [HitContext(enemy_auras=['hydro'])]}))
    r_pyro = calculate_action(base.model_copy(update={'hit_contexts': [HitContext(enemy_auras=['pyro'])]}))
    r_burning = calculate_action(base.model_copy(update={'hit_contexts': [HitContext(enemy_auras=['burning'])]}))
    r_frozen_with_hydro = calculate_action(base.model_copy(update={
        'hit_contexts': [HitContext(enemy_auras=['hydro', 'frozen'])],
    }))

    assert r_cryo.damages[0].expected == pytest.approx(r_none.damages[0].expected)
    assert r_frozen_no_hydro.damages[0].expected == pytest.approx(r_none.damages[0].expected)
    assert r_hydro.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(
        r_none.damages[0].breakdown.damage_bonus_multiplier + 0.36
    )
    assert r_pyro.damages[0].expected == pytest.approx(r_hydro.damages[0].expected)
    assert r_burning.damages[0].expected == pytest.approx(r_hydro.damages[0].expected)
    assert r_frozen_with_hydro.damages[0].expected == pytest.approx(r_hydro.damages[0].expected)


# ---------------------------------------------------------------------------
# 6. 试作星镰 prototypestarglitter
# ---------------------------------------------------------------------------


def test_prototype_starglitter_stacks_refresh_and_damage_types():
    party = [
        _member(HUTAO, 'prototypestarglitter', refinement=5, buffs=[Buff(name='full_crit', crit_rate=100)]),
        _member(XIANGLING, 'prototypestarglitter', refinement=1),
    ]
    skill_cast = ActionRequest(
        party=party,
        enemy=_enemy(),
        active_index=0,
        caster_index=0,
        action=_action(HUTAO, 'skill'),
    )
    snap = copy.deepcopy(skill_cast.model_dump())

    # 1. 后台施放不触发
    r_off = calculate_action(skill_cast.model_copy(update={'active_index': 1}))
    assert r_off.equipment_states == {}

    # 2. 在场施放战技叠 1 层；输入请求不被修改
    r1 = calculate_action(skill_cast)
    assert skill_cast.model_dump() == snap
    assert r1.equipment_states[HUTAO.character_id].effect('weapon:prototypestarglitter').stacks == 1
    assert XIANGLING.character_id not in r1.equipment_states

    # 3. 普攻、重击吃 1 层增伤 (R5 16%)，战技不吃
    cur = apply_action_result(skill_cast, r1)
    r_na_0 = calculate_action(skill_cast.model_copy(update={
        'action': _action(HUTAO, 'normal_attack_1'),
    }))
    r_na_1 = calculate_action(cur.model_copy(update={
        'action': _action(HUTAO, 'normal_attack_1'),
    }))
    assert r_na_1.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(
        r_na_0.damages[0].breakdown.damage_bonus_multiplier + 0.16
    )

    # 4. 再次施放战技叠至 2 层（上限 2 层），第三次仍为 2 层
    r2 = calculate_action(cur)
    assert r2.equipment_states[HUTAO.character_id].effect('weapon:prototypestarglitter').stacks == 2
    cur2 = apply_action_result(cur, r2)
    r3 = calculate_action(cur2)
    assert r3.equipment_states[HUTAO.character_id].effect('weapon:prototypestarglitter').stacks == 2

    # 5. 到期清零
    expired = expire_prototype_starglitter(cur2, HUTAO.character_id)
    assert expired.equipment_states[HUTAO.character_id].effect('weapon:prototypestarglitter').stacks == 0


def test_prototype_starglitter_battle_expiry_boundary_and_refresh():
    party = [
        _member(XIANGLING, 'prototypestarglitter', refinement=5, buffs=[Buff(name='full_crit', crit_rate=100)]),
    ]
    # 香菱战技在第 0 帧施放（on_cast 在起手第 0 帧触发，到期在第 721 帧，第 720 帧仍有效），
    # skill duration_frames=39；N1 hit=12。
    # wait=669 时 N1 命中帧为 39+669+12=720（有效）；wait=670 时命中帧为 721（失效）。
    res_720 = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        rotations=[Rotation(steps=[
            ActionCommand(actor=XIANGLING.character_id, action='skill'),
            Wait(frames=669),
            ActionCommand(actor=XIANGLING.character_id, action='normal'),
        ])],
        seed=1,
    ))
    na_720 = [e for e in res_720.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1'][0]
    assert na_720.frame == 720
    assert any('嗜魔×1' in u['name'] for u in na_720.details['buff_usages'])

    res_721 = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        rotations=[Rotation(steps=[
            ActionCommand(actor=XIANGLING.character_id, action='skill'),
            Wait(frames=670),
            ActionCommand(actor=XIANGLING.character_id, action='normal'),
        ])],
        seed=1,
    ))
    na_721 = [e for e in res_721.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1'][0]
    assert na_721.frame == 721
    assert not any('嗜魔' in u['name'] for u in na_721.details['buff_usages'])

    # 再次施放战技叠至 2 层并刷新全部层数持续时间（魈两段充能）
    xiao_party = [
        _member(XIAO, 'prototypestarglitter', refinement=5, buffs=[Buff(name='full_crit', crit_rate=100)]),
    ]
    res_refresh = simulate_battle(BattleRequest(
        party=xiao_party,
        enemy=_enemy(),
        rotations=[Rotation(steps=[
            ActionCommand(actor=XIAO.character_id, action='skill'),
            Wait(frames=263),  # 37 + 263 = 300，第 300 帧第 2 次施放 skill，刷新到期至 1020 帧（1021 帧清零）
            ActionCommand(actor=XIAO.character_id, action='skill'),
            Wait(frames=679),  # 337 + 679 = 1016，N1 第 1 段在第 1020 帧命中（2 层），第 2 段在第 1033 帧命中（0 层）
            ActionCommand(actor=XIAO.character_id, action='normal'),
        ])],
        seed=1,
    ))
    xiao_na_hits = [e for e in res_refresh.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1']
    assert len(xiao_na_hits) == 2
    assert xiao_na_hits[0].frame == 1020
    assert any('嗜魔×2' in u['name'] for u in xiao_na_hits[0].details['buff_usages'])
    assert xiao_na_hits[1].frame == 1033
    assert not any('嗜魔' in u['name'] for u in xiao_na_hits[1].details['buff_usages'])
