"""五把四星单手剑（条件与一次性触发类）验收测试。"""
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
    HealthChange,
    HealthState,
    HitContext,
    PartyMember,
    Rotation,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    resolve_character_id,
    simulate_battle,
)
from gi_simulator.catalog.characters import KAEYA, KEQING
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.equipment.weapons.blackcliff.definition import mechanisms_for as blackcliff_mechanisms_for
from gi_simulator.equipment.weapons.blackcliff.mechanics import expire_blackcliff
from gi_simulator.equipment.weapons.blackcliff.models import BlackcliffInputs
from gi_simulator.equipment.weapons.sword_of_descension.models import SwordOfDescensionInputs
from gi_simulator.equipment.weapons.the_alley_flash.mechanics import expire_the_alley_flash
from gi_simulator.equipment.weapons.the_black_sword.mechanics import expire_the_black_sword
from gi_simulator.models.weapons import WeaponBuild


def _member(character, weapon_key, refinement=1, *, always_proc=False, buffs=None):
    char_key = character.key if hasattr(character, 'key') else character
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement, always_proc=always_proc),
        buffs=list(buffs or ()),
    )


def _enemy():
    return Enemy(level=90)


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述变更报错
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('key,expected_r1,expected_r5', [
    ('blackclifflongsword', [12.0], [24.0]),
    ('swordofdescension', [50.0, 200.0, 66.0], [50.0, 200.0, 66.0]),
    ('theblacksword', [20.0, 60.0], [40.0, 100.0]),
    ('festeringdesire', [16.0, 6.0], [32.0, 12.0]),
    ('thealleyflash', [12.0], [24.0]),
])
def test_refinement_parameters_and_description_validation(tmp_path, key, expected_r1, expected_r5):
    _, _, _, ranks = read_weapon_data(key)
    assert ranks[0] == expected_r1
    assert ranks[4] == expected_r5

    # 复制一份夹具并篡改 r1 描述，校验必须报错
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
# 2. 黑岩长剑 blackclifflongsword
# ---------------------------------------------------------------------------


def test_blackcliff_mechanisms_generator():
    m = blackcliff_mechanisms_for('blackcliffslasher', '乘胜追击')
    assert m[0]['id'] == 'weapon:blackcliffslasher.attack'
    assert m[1]['id'] == 'weapon:blackcliffslasher.expiry'
    assert m[0]['name'] == '乘胜追击'


def test_blackcliff_stacks_overwrite_expiry_and_isolation():
    party = [_member(KEQING, 'blackclifflongsword', refinement=1), _member(KAEYA, 'blackclifflongsword', refinement=5)]
    req = ActionRequest(
        party=party,
        enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
        active_index=0,
        hit_contexts=[HitContext(hit=True, critical=True)],
        equipment_inputs={KEQING.character_id: {'weapon:blackclifflongsword': BlackcliffInputs(enemy_defeated=True)}},
    )
    snapshot_before = copy.deepcopy(req.model_dump())

    # 1. 第 1 次击败：获得 1 层，输入被消费，不污染调用方请求
    res1 = calculate_action(req)
    assert req.model_dump() == snapshot_before
    assert res1.equipment_states[KEQING.character_id].effect('weapon:blackclifflongsword').slots == [True, False, False]
    assert res1.equipment_states[KEQING.character_id].effect('weapon:blackclifflongsword').next_slot == 1
    assert KAEYA.character_id not in res1.equipment_states

    # 连续传递结果，验证输入已被消费（再次命中不再叠层）
    req2 = apply_action_result(req, res1)
    assert not req2.equipment_inputs
    res2 = calculate_action(req2)
    assert res2.equipment_states[KEQING.character_id].effect('weapon:blackclifflongsword').slots == [True, False, False]

    # 2. 叠满 3 层，第 4 次覆盖最早的一层（slot 0 -> next_slot 变为 1）
    cur = req2
    for expected_slots, expected_next in (
        ([True, True, False], 2),
        ([True, True, True], 0),
        ([True, True, True], 1),
    ):
        cur = cur.model_copy(update={
            'equipment_inputs': {KEQING.character_id: {'weapon:blackclifflongsword': BlackcliffInputs(enemy_defeated=True)}},
        })
        r = calculate_action(cur)
        st = r.equipment_states[KEQING.character_id].effect('weapon:blackclifflongsword')
        assert st.slots == expected_slots
        assert st.next_slot == expected_next
        cur = apply_action_result(cur, r)

    # 3. 3 层攻击力加成 = 3 * 12% = 36%（凯亚仍为 0 层）
    dmg_3 = calculate_action(cur).damages[0].critical
    base_req = ActionRequest(
        party=party, enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
        active_index=0, hit_contexts=[HitContext(hit=True, critical=True)],
    )
    dmg_0 = calculate_action(base_req).damages[0].critical
    assert dmg_3 / dmg_0 == pytest.approx(1.36)

    # 4. 独立到期 slot 1，变为 2 层
    cur_expired = expire_blackcliff(cur, KEQING.character_id, slot=1)
    assert cur_expired.equipment_states[KEQING.character_id].effect('weapon:blackclifflongsword').slots == [True, False, True]
    dmg_2 = calculate_action(cur_expired).damages[0].critical
    assert dmg_2 / dmg_0 == pytest.approx(1.24)

    # 5. 后台或未命中不触发
    off_req = base_req.model_copy(update={
        'active_index': 1,
        'equipment_inputs': {KEQING.character_id: {'weapon:blackclifflongsword': BlackcliffInputs(enemy_defeated=True)}},
    })
    res_off = calculate_action(off_req)
    assert res_off.equipment_states.get(KEQING.character_id) is None

    miss_req = base_req.model_copy(update={
        'hit_contexts': [HitContext(hit=False, critical=False)],
        'equipment_inputs': {KEQING.character_id: {'weapon:blackclifflongsword': BlackcliffInputs(enemy_defeated=True)}},
    })
    res_miss = calculate_action(miss_req)
    assert res_miss.equipment_states.get(KEQING.character_id) is None


# ---------------------------------------------------------------------------
# 3. 降临之剑 swordofdescension
# ---------------------------------------------------------------------------


def test_sword_of_descension_traveler_buff_and_explicit_proc():
    # 旅行者空 (10000005) 与非旅行者刻晴对比 flat_attack +66
    aether_id = resolve_character_id('aether')
    party = [_member(aether_id, 'swordofdescension'), _member(KEQING, 'swordofdescension')]
    from gi_simulator.engine.member_stats import resolve_member_snapshot
    req = ActionRequest(
        party=party, enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
        caster_index=1, active_index=1,
    )
    aether_stats = resolve_member_snapshot(req, 0)
    assert any(b.flat_attack == 66.0 for b in aether_stats.buffs)
    keqing_stats = resolve_member_snapshot(req, 1)
    assert not any(b.flat_attack == 66.0 for b in keqing_stats.buffs)

    # 显式动作：未提供 ready 报错；proc=False 不触发也不进冷却；proc=True 触发并进 10 秒冷却
    with pytest.raises(ValueError, match='ready'):
        calculate_action(req.model_copy(update={'hit_contexts': [HitContext(hit=True, critical=True)]}))

    fail_req = req.model_copy(update={
        'hit_contexts': [HitContext(
            hit=True, critical=True,
            equipment_inputs={KEQING.character_id: {'weapon:swordofdescension': SwordOfDescensionInputs(ready=True, proc=False)}},
        )],
    })
    fail_res = calculate_action(fail_req)
    assert fail_res.state_events == []

    # 战技不触发
    skill_req = req.model_copy(update={
        'action': SkillAction(character_key='keqing', character_id=KEQING.character_id, key='skill'),
        'hit_contexts': [HitContext(hit=True, critical=True)],
    })
    assert not any(e.key == 'swordofdescension.cooldown' for e in calculate_action(skill_req).state_events)

    # 必定触发模式（always_proc=True）跳过 proc=None
    always_party = [_member(KEQING, 'swordofdescension', always_proc=True)]
    always_req = ActionRequest(
        party=always_party, enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
        active_index=0,
        hit_contexts=[HitContext(
            hit=True, critical=False,
            equipment_inputs={KEQING.character_id: {'weapon:swordofdescension': SwordOfDescensionInputs(ready=True, proc=None)}},
        )],
    )
    always_res = calculate_action(always_req)
    assert len(always_res.state_events) == 1
    assert always_res.state_events[0].duration == 10


def test_sword_of_descension_battle_delay_cooldown_and_always_proc():
    # always_proc=True：首段普攻命中后 1 帧造成物理伤害，10 秒（600 帧）冷却边界
    party = [_member(KEQING, 'swordofdescension', always_proc=True)]
    out = simulate_battle(BattleRequest(
        party=party, seed=0, log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=550),
            ActionCommand(action='normal_attack_1'),  # 冷却中
            Wait(frames=60),
            ActionCommand(action='normal_attack_1'),  # 冷却已过
            Wait(frames=20),
        ])],
    ))
    assert out.completed, out.error
    procs = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '降临之剑·降世']
    normals = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] != '降临之剑·降世']
    assert len(normals) == 3
    assert len(procs) == 2
    assert procs[0].frame == normals[0].frame + 1
    assert procs[1].frame == normals[2].frame + 1

    # 后台不触发
    out_off = simulate_battle(BattleRequest(
        party=[_member(KAEYA, 'swordofdescension', always_proc=True), _member(KEQING, 'thealleyflash')],
        seed=0, log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),  # 凯亚爆发后切刻晴，凯亚后台冰棱命中不触发
            Swap(actor='keqing'),
            Wait(frames=180),
        ])],
    ))
    assert out_off.completed, out_off.error
    assert not [e for e in out_off.logs if e.kind == 'damage' and e.details['skill'] == '降临之剑·降世']


# ---------------------------------------------------------------------------
# 4. 黑剑 theblacksword
# ---------------------------------------------------------------------------


def test_the_black_sword_damage_bonus_and_crit_heal():
    # 1. 普攻/重击增伤生效且为 live，战技不吃
    party_bs = [_member(KEQING, 'theblacksword', refinement=5, buffs=[Buff(name='atk', attack_percent=50)])]
    party_none = [PartyMember(character=load_character(KEQING.key), buffs=[Buff(name='atk', attack_percent=50)])]
    req_na = ActionRequest(
        party=party_bs, enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
        active_index=0, hit_contexts=[HitContext(hit=True, critical=True)],
        health_states={KEQING.character_id: HealthState(current=10000, maximum=20000)},
    )
    res_na = calculate_action(req_na)
    assert len(res_na.state_events) == 1
    assert res_na.state_events[0].duration == 5

    # 未暴击不触发治疗冷却
    req_nocrit = req_na.model_copy(update={'hit_contexts': [HitContext(hit=True, critical=False)]})
    assert calculate_action(req_nocrit).state_events == []

    # 冷却中暴击不再触发，expire 后恢复
    req_cd = apply_action_result(req_na, res_na).model_copy(update={'hit_contexts': [HitContext(hit=True, critical=True)]})
    assert calculate_action(req_cd).state_events == []
    req_expired = expire_the_black_sword(req_cd, KEQING.character_id)
    assert len(calculate_action(req_expired).state_events) == 1

    # 按帧战斗：普攻暴击立即治疗（含治疗加成），5 秒冷却边界
    party_heal = [_member(
        KEQING, 'theblacksword', refinement=1,
        buffs=[Buff(name='stats', crit_rate=100, healing_bonus=25)],
    )]
    out = simulate_battle(BattleRequest(
        party=party_heal, seed=0, log_mode='full',
        health_states={KEQING.character_id: HealthState(current=5000, maximum=20000)},
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=250),
            ActionCommand(action='normal_attack_1'),  # 5 秒（300 帧）冷却未过
            Wait(frames=30),
            ActionCommand(action='normal_attack_1'),  # 冷却已过
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    heals = [e for e in out.logs if e.kind == 'healing']
    normals = [e for e in out.logs if e.kind == 'damage']
    assert len(heals) == 2
    assert heals[0].frame == normals[0].frame
    assert heals[1].frame == normals[2].frame
    # 独立计算期望治疗量：ATK * 0.60 * (1 + 0.25)
    from gi_simulator.engine.member_stats import resolve_member_stats
    atk = resolve_member_stats(ActionRequest(
        party=party_heal, enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
    ), 0)['attack']
    expected_heal = atk * 0.60 * 1.25
    assert heals[0].details['amount'] == pytest.approx(expected_heal, rel=1e-6)


# ---------------------------------------------------------------------------
# 5. 腐殖之剑 festeringdesire
# ---------------------------------------------------------------------------


def test_festering_desire_skill_bonus_and_live_snapshot():
    party_r1 = [_member(KAEYA, 'festeringdesire', refinement=1)]
    party_r5 = [_member(KAEYA, 'festeringdesire', refinement=5)]

    # 战技吃增伤和暴击率，普攻不吃
    req_skill = ActionRequest(
        party=party_r5, enemy=_enemy(),
        action=SkillAction(character_key='kaeya', character_id=KAEYA.character_id, key='skill'),
        active_index=0,
    )
    res_skill = calculate_action(req_skill)
    assert res_skill.damages[0].effective_crit_rate == pytest.approx(0.05 + 0.12, abs=1e-6)
    assert any('腐殖之剑' in u.name for u in res_skill.damages[0].buff_usages)

    req_na = req_skill.model_copy(update={
        'action': SkillAction(character_key='kaeya', character_id=KAEYA.character_id, key='normal_attack_1'),
    })
    res_na = calculate_action(req_na)
    assert res_na.damages[0].effective_crit_rate == pytest.approx(0.05, abs=1e-6)
    assert not any('腐殖之剑' in u.name for u in res_na.damages[0].buff_usages)

    # r1 < r5
    res_r1 = calculate_action(req_skill.model_copy(update={'party': party_r1}))
    assert res_r1.damages[0].effective_crit_rate == pytest.approx(0.05 + 0.06, abs=1e-6)
    assert res_skill.damages[0].critical > res_r1.damages[0].critical


# ---------------------------------------------------------------------------
# 6. 暗巷闪光 thealleyflash
# ---------------------------------------------------------------------------


def test_the_alley_flash_damage_bonus_and_lockout():
    party = [_member(KEQING, 'thealleyflash', refinement=5, buffs=[Buff(name='cr', crit_rate=100)])]
    req = ActionRequest(
        party=party, enemy=_enemy(),
        action=SkillAction(character_key='keqing', character_id=KEQING.character_id, key='normal_attack_1'),
        active_index=0, hit_contexts=[HitContext(hit=True, critical=True)],
        health_states={KEQING.character_id: HealthState(current=15000, maximum=20000)},
    )
    dmg_active = calculate_action(req).damages[0].critical

    # 外部受伤扣血 -> 失效 5 秒；自身扣血（reason='drain'）不触发
    from gi_simulator.engine.health import settle_health
    from gi_simulator.models.actions import ActionEffects
    req_self = req.model_copy(deep=True)
    effects_self = ActionEffects()
    settle_health(req_self, [HealthChange(source_id=KEQING.character_id, target_id=KEQING.character_id, amount=-500.0, reason='drain')], effects_self)
    assert req_self.equipment_states.get(KEQING.character_id) is None
    assert effects_self.state_events == []

    req_locked = req.model_copy(deep=True)
    effects_dmg = ActionEffects()
    settle_health(req_locked, [HealthChange(source_id=KEQING.character_id, target_id=KEQING.character_id, amount=-500.0, reason='damage')], effects_dmg)
    assert not req_locked.equipment_states[KEQING.character_id].effect('weapon:thealleyflash').active
    assert len(effects_dmg.state_events) == 1
    assert effects_dmg.state_events[0].duration == 5

    dmg_locked = calculate_action(req_locked).damages[0].critical
    assert dmg_active > dmg_locked

    # 独立校验增伤比例：r5 为 +24% damage_bonus（无其他增伤时比值为 1.24）
    assert dmg_active / dmg_locked == pytest.approx(1.24, rel=1e-6)

    # 到期后恢复
    req_restored = expire_the_alley_flash(req_locked, KEQING.character_id)
    assert req_restored.equipment_states[KEQING.character_id].effect('weapon:thealleyflash').active
    assert calculate_action(req_restored).damages[0].critical == pytest.approx(dmg_active, rel=1e-6)

    # 按帧战斗：受伤失效 5 秒，期间再次受伤刷新 5 秒
    out = simulate_battle(BattleRequest(
        party=party, enemy=_enemy(), seed=0, log_mode='full',
        health_states={KEQING.character_id: HealthState(current=15000, maximum=20000)},
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', incoming_damage=100.0),  # t=0 受伤 -> 失效至 300
            Wait(frames=180),
            ActionCommand(action='normal_attack_1', incoming_damage=100.0),  # t=180+ 受伤 -> 刷新至 +300
            Wait(frames=150),
            ActionCommand(action='normal_attack_1'),  # 若未刷新此时已恢复，刷新后仍在失效期
            Wait(frames=200),
            ActionCommand(action='normal_attack_1'),  # 此时失效已结束，恢复增伤
        ])],
    ))
    assert out.completed, out.error
    dmgs = [e.details['amount'] for e in out.logs if e.kind == 'damage']
    # 第 1 次在命中后才触发失效，吃满增伤；第 2、3 次在失效期；第 4 次已恢复
    assert dmgs[0] == pytest.approx(dmg_active, rel=1e-6)
    assert dmgs[1] == pytest.approx(dmg_locked, rel=1e-6)
    assert dmgs[2] == pytest.approx(dmg_locked, rel=1e-6)
    assert dmgs[3] == pytest.approx(dmg_active, rel=1e-6)
