"""五把四星双手剑（试作古华、雪葬的星银、雨裁）机制与按帧战斗测试。"""
import copy

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    BattleRequest,
    Enemy,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    calculate_action,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.lions_roar.definition import MECHANISMS as LIONS_ROAR_MECHANISMS
from gi_simulator.equipment.weapons.lions_roar.definition import RAINSLASHER_MECHANISMS
from gi_simulator.equipment.weapons.lions_roar.validation import validate_passive as validate_lions_roar
from gi_simulator.equipment.weapons.lions_roar.validation import validate_rainslasher_passive
from gi_simulator.equipment.weapons.prototype_archaic.definition import (
    COOLDOWN as ARCHAIC_COOLDOWN,
    COOLDOWN_KEY as ARCHAIC_COOLDOWN_KEY,
    MECHANISMS as ARCHAIC_MECHANISMS,
)
from gi_simulator.equipment.weapons.prototype_archaic.models import PrototypeArchaicInputs
from gi_simulator.equipment.weapons.prototype_archaic.validation import validate_passive as validate_archaic
from gi_simulator.equipment.weapons.snowtombed_starsilver.definition import (
    COOLDOWN as STARSILVER_COOLDOWN,
    COOLDOWN_KEY as STARSILVER_COOLDOWN_KEY,
    MECHANISMS as STARSILVER_MECHANISMS,
)
from gi_simulator.equipment.weapons.snowtombed_starsilver.models import SnowtombedStarsilverInputs
from gi_simulator.equipment.weapons.snowtombed_starsilver.validation import validate_passive as validate_starsilver
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import ActionRequest, Skill
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.beidou import actions as beidou_actions
from gi_simulator.skills.razor import actions as razor_actions


def _razor_party(weapon, *, off_field=False, extra=()):
    razor = load_character('razor')
    if off_field:
        on_field = load_character('beidou')
        return [
            PartyMember(character=on_field, weapon=load_weapon('wolfsgravestone')),
            PartyMember(character=razor, weapon=weapon),
            *(PartyMember(character=load_character(k)) for k in extra),
        ], razor.id
    return [
        PartyMember(character=razor, weapon=weapon),
        *(PartyMember(character=load_character(k)) for k in extra),
    ], razor.id


# ---------------------------------------------------------------------------
# 参数、描述校验与机制注册
# ---------------------------------------------------------------------------

def test_refinement_parameters_and_validation_errors():
    for r in range(1, 6):
        w_archaic = load_weapon('prototypearchaic', refinement=r)
        assert resolve_weapon_properties(w_archaic)[3] == [240.0 + 60.0 * (r - 1)]

        w_silver = load_weapon('snowtombedstarsilver', refinement=r)
        assert resolve_weapon_properties(w_silver)[3] == [
            60.0 + 10.0 * (r - 1),
            80.0 + 15.0 * (r - 1),
            200.0 + 40.0 * (r - 1),
        ]

        w_rain = load_weapon('rainslasher', refinement=r)
        assert resolve_weapon_properties(w_rain)[3] == [20.0 + 4.0 * (r - 1)]

    with pytest.raises(ValueError):
        validate_archaic({'description': '描述已改', 'values': ['240%']}, 1)
    with pytest.raises(ValueError):
        validate_archaic({'description': '普通攻击和重击命中时，有50%的概率对小范围内的敌人造成240%攻击力的额外伤害。该效果每15秒只能触发一次。', 'values': ['240%', '50%']}, 1)

    with pytest.raises(ValueError):
        validate_starsilver({'description': '描述已改', 'values': ['60%', '80%', '200%']}, 1)
    with pytest.raises(ValueError):
        validate_starsilver({'description': 'x', 'values': ['60%', '80%']}, 1)

    with pytest.raises(ValueError):
        validate_rainslasher_passive({'description': '对处于火元素或雷元素影响下的敌人，造成的伤害提高20%。', 'values': ['20%']}, 1)
    with pytest.raises(ValueError):
        validate_lions_roar({'description': '对处于水元素或雷元素影响下的敌人，造成的伤害提高20%。', 'values': ['20%']}, 1)

    for key, mechs in (
        ('prototypearchaic', ARCHAIC_MECHANISMS),
        ('snowtombedstarsilver', STARSILVER_MECHANISMS),
        ('rainslasher', RAINSLASHER_MECHANISMS),
        ('lionsroar', LIONS_ROAR_MECHANISMS),
    ):
        assert equipment_registration(f'weapon:{key}').mechanisms_loader is not None
        for m in mechs:
            assert m['id'].startswith(f'weapon:{key}.')
            assert resolve(m['implementation'])


# ---------------------------------------------------------------------------
# 试作古华
# ---------------------------------------------------------------------------

def _razor_na_action():
    return razor_actions.normal_attack_1()


def test_prototype_archaic_explicit_triggers_and_guards():
    weapon = load_weapon('prototypearchaic', refinement=3)
    party, razor_id = _razor_party(weapon)
    action = _razor_na_action()

    # 正常触发：进入 15 秒限频
    req = ActionRequest(
        action=action,
        party=party,
        hit_contexts=[HitContext(equipment_inputs={razor_id: {'weapon:prototypearchaic': PrototypeArchaicInputs(ready=True, proc=True)}})],
    )
    snapshot_req = copy.deepcopy(req)
    res = calculate_action(req)
    assert req == snapshot_req
    assert len(res.state_events) == 1
    ev = res.state_events[0]
    assert ev.key == ARCHAIC_COOLDOWN_KEY and ev.operation == 'activate' and ev.duration == ARCHAIC_COOLDOWN

    # 概率失败：不进入冷却
    fail_req = ActionRequest(
        action=action,
        party=party,
        hit_contexts=[HitContext(equipment_inputs={razor_id: {'weapon:prototypearchaic': PrototypeArchaicInputs(ready=True, proc=False)}})],
    )
    assert calculate_action(fail_req).state_events == []

    # 限频未就绪：不触发
    cd_req = ActionRequest(
        action=action,
        party=party,
        hit_contexts=[HitContext(equipment_inputs={razor_id: {'weapon:prototypearchaic': PrototypeArchaicInputs(ready=False, proc=True)}})],
    )
    assert calculate_action(cd_req).state_events == []

    # 未命中 / 后台 / 非普攻重击：不触发
    miss_req = ActionRequest(
        action=action,
        party=party,
        hit_contexts=[HitContext(hit=False)],
    )
    assert calculate_action(miss_req).state_events == []

    off_party, _ = _razor_party(weapon, off_field=True)
    off_req = ActionRequest(action=action, party=off_party, hit_contexts=[HitContext()])
    assert calculate_action(off_req).state_events == []

    skill_req = ActionRequest(action=razor_actions.cast_skill(), party=party, hit_contexts=[HitContext()])
    assert [e for e in calculate_action(skill_req).state_events if e.key == ARCHAIC_COOLDOWN_KEY] == []

    # 缺少显式输入时报错
    with pytest.raises(ValueError, match='ready'):
        calculate_action(ActionRequest(action=action, party=party, hit_contexts=[HitContext()]))
    with pytest.raises(ValueError, match='probability'):
        calculate_action(ActionRequest(
            action=action,
            party=party,
            hit_contexts=[HitContext(equipment_inputs={razor_id: {'weapon:prototypearchaic': PrototypeArchaicInputs(ready=True)}})],
        ))

    # always_proc=True 时不需要 proc
    always_party, _ = _razor_party(WeaponBuild(key='prototypearchaic', refinement=1, always_proc=True))
    always_req = ActionRequest(
        action=action,
        party=always_party,
        hit_contexts=[HitContext(equipment_inputs={razor_id: {'weapon:prototypearchaic': PrototypeArchaicInputs(ready=True)}})],
    )
    assert len(calculate_action(always_req).state_events) == 1


def test_prototype_archaic_battle_timing_cooldown_and_snapshot():
    razor = load_character('razor')
    beidou = load_character('beidou')
    weapon = WeaponBuild(key='prototypearchaic', refinement=5, always_proc=True)

    # 1 帧后命中、15 秒限频边界、多人同武器状态隔离
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=razor, weapon=weapon),
            PartyMember(character=beidou, weapon=weapon),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),  # 命中后 1 帧触发粉碎
            Wait(frames=60),
            ActionCommand(action='normal_attack_1'),  # 距上次触发不足 900 帧，不触发
            Wait(frames=900),
            ActionCommand(action='normal_attack_1'),  # 超过 900 帧，再次触发
            Swap(actor='beidou'),
            ActionCommand(action='normal_attack_1'),  # 北斗独立冷却，立即触发
            Wait(frames=20),
        ])],
        log_mode='full',
        seed=0,
    ))
    assert out.completed, out.error
    procs = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '试作古华·粉碎']
    assert len(procs) == 3
    razor_na = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == razor.id and e.details['skill'] != '试作古华·粉碎']
    beidou_na = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == beidou.id and e.details['skill'] != '试作古华·粉碎']
    assert procs[0].frame == razor_na[0] + 1
    assert procs[1].frame == razor_na[2] + 1
    assert procs[2].frame == beidou_na[0] + 1
    assert procs[0].details['element'] == 'none'

    # 验证触发帧锁面板：与直接用当时面板计算的 480% 物理伤害一致
    expected = calculate_action(ActionRequest(
        party=[PartyMember(character=razor, weapon=weapon)],
        action=Skill(name='试作古华·粉碎', multiplier=480.0, element=Element.NONE),
        enemy=Enemy(),
    )).damages[0]
    assert procs[0].details['critical'] in (True, False)
    expected_amount = expected.critical if procs[0].details['critical'] else expected.non_critical
    assert procs[0].details['amount'] == pytest.approx(expected_amount)


# ---------------------------------------------------------------------------
# 雪葬的星银
# ---------------------------------------------------------------------------

def test_snowtombed_starsilver_explicit_auras_and_r5_no_proc_needed():
    # R1 需要 proc，且根据 enemy_auras 决定倍率
    w_r1 = load_weapon('snowtombedstarsilver', refinement=1)
    party_r1, razor_id = _razor_party(w_r1)
    action = _razor_na_action()

    for auras, expected_mult in (
        (('cryo',), 200.0),
        (('frozen',), 200.0),
        (('pyro',), 80.0),
        ((), 80.0),
        (None, 80.0),
    ):
        collector = TraceCollector('full')
        res = calculate_action(ActionRequest(
            action=action,
            party=party_r1,
            hit_contexts=[HitContext(
                enemy_auras=auras,
                equipment_inputs={razor_id: {'weapon:snowtombedstarsilver': SnowtombedStarsilverInputs(ready=True, proc=True)}},
            )],
        ), explanation=collector)
        assert len(res.state_events) == 1
        assert res.state_events[0].key == STARSILVER_COOLDOWN_KEY
        assert res.state_events[0].duration == STARSILVER_COOLDOWN
        assert res.state_events[0].amount == expected_mult
        if auras is None:
            assert any(entry.details.get('reason') == 'enemy_auras_not_provided' for entry in collector.entries)

    # 概率失败不进冷却
    fail_res = calculate_action(ActionRequest(
        action=action,
        party=party_r1,
        hit_contexts=[HitContext(
            enemy_auras=('cryo',),
            equipment_inputs={razor_id: {'weapon:snowtombedstarsilver': SnowtombedStarsilverInputs(ready=True, proc=False)}},
        )],
    ))
    assert fail_res.state_events == []

    # R1 缺少 proc 报错
    with pytest.raises(ValueError, match='probability'):
        calculate_action(ActionRequest(
            action=action,
            party=party_r1,
            hit_contexts=[HitContext(
                equipment_inputs={razor_id: {'weapon:snowtombedstarsilver': SnowtombedStarsilverInputs(ready=True)}},
            )],
        ))

    # R5 概率为 100%，不需要 proc 即可触发
    w_r5 = load_weapon('snowtombedstarsilver', refinement=5)
    party_r5, _ = _razor_party(w_r5)
    r5_res = calculate_action(ActionRequest(
        action=action,
        party=party_r5,
        hit_contexts=[HitContext(
            enemy_auras=('frozen',),
            equipment_inputs={razor_id: {'weapon:snowtombedstarsilver': SnowtombedStarsilverInputs(ready=True)}},
        )],
    ))
    assert len(r5_res.state_events) == 1
    assert r5_res.state_events[0].amount == 360.0


def test_snowtombed_starsilver_battle_cryo_vs_none_and_r5_no_rng():
    freminet = load_character('freminet')
    razor = load_character('razor')
    w_r5 = load_weapon('snowtombedstarsilver', refinement=5)

    # 菲米尼先放战技挂冰，再普攻触发霜葬（100% 触发，不消耗 RNG，使用 360% 倍率）
    out_cryo = simulate_battle(BattleRequest(
        party=[PartyMember(character=freminet, weapon=w_r5)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=20),
        ])],
        log_mode='full',
        seed=0,
    ))
    assert out_cryo.completed, out_cryo.error
    proc_cryo = next(e for e in out_cryo.logs if e.kind == 'damage' and e.details['skill'] == '雪葬的星银·霜葬')
    freminet_na = next(e for e in out_cryo.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1')
    assert proc_cryo.frame == freminet_na.frame + 1

    exp_cryo = calculate_action(ActionRequest(
        party=[PartyMember(character=freminet, weapon=w_r5)],
        action=Skill(name='雪葬的星银·霜葬', multiplier=360.0, element=Element.NONE),
        enemy=Enemy(),
    )).damages[0]
    assert proc_cryo.details['amount'] == pytest.approx(
        exp_cryo.critical if proc_cryo.details['critical'] else exp_cryo.non_critical
    )

    # 雷泽无冰附着，普攻触发霜葬使用 140% 倍率
    out_none = simulate_battle(BattleRequest(
        party=[PartyMember(character=razor, weapon=w_r5)],
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=20)])],
        log_mode='full',
        seed=0,
    ))
    assert out_none.completed, out_none.error
    proc_none = next(e for e in out_none.logs if e.kind == 'damage' and e.details['skill'] == '雪葬的星银·霜葬')
    exp_none = calculate_action(ActionRequest(
        party=[PartyMember(character=razor, weapon=w_r5)],
        action=Skill(name='雪葬的星银·霜葬', multiplier=140.0, element=Element.NONE),
        enemy=Enemy(),
    )).damages[0]
    assert proc_none.details['amount'] == pytest.approx(
        exp_none.critical if proc_none.details['critical'] else exp_none.non_critical
    )


# ---------------------------------------------------------------------------
# 雨裁（共用 lions_roar 包）
# ---------------------------------------------------------------------------

def test_rainslasher_auras_and_lions_roar_unchanged():
    beidou = load_character('beidou')
    w_rain = load_weapon('rainslasher', refinement=5)  # +36% dmg bonus
    party_rain = [PartyMember(character=beidou, weapon=w_rain)]
    skill = beidou_actions.skill_base()

    # 水、雷、水雷并存均增伤
    for auras in (('hydro',), ('electro',), ('hydro', 'electro')):
        res = calculate_action(ActionRequest(
            party=party_rain,
            action=skill,
            enemy=Enemy(),
            hit_contexts=[HitContext(enemy_auras=auras)],
        )).damages[0]
        assert any(u.origin.source == 'weapon:rainslasher' and u.values.get('damage_bonus') == pytest.approx(0.36) for u in res.buff_usages)

    # 冻结、激化、火、冰、空、None 均不增伤
    for auras in (('frozen',), ('quicken',), ('pyro',), ('cryo',), (), None):
        res = calculate_action(ActionRequest(
            party=party_rain,
            action=skill,
            enemy=Enemy(),
            hit_contexts=[HitContext(enemy_auras=auras)],
        )).damages[0]
        assert not any(u.origin.source == 'weapon:rainslasher' for u in res.buff_usages)

    # 匣里龙吟仍只认火/雷/燃烧，不认水
    keqing = load_character('keqing')
    w_lion = load_weapon('lionsroar', refinement=1)
    party_lion = [PartyMember(character=keqing, weapon=w_lion)]
    res_lion_hydro = calculate_action(ActionRequest(
        party=party_lion,
        action=skill,
        enemy=Enemy(),
        hit_contexts=[HitContext(enemy_auras=('hydro',))],
    )).damages[0]
    assert not any(u.origin.source == 'weapon:lionsroar' for u in res_lion_hydro.buff_usages)
    res_lion_electro = calculate_action(ActionRequest(
        party=party_lion,
        action=skill,
        enemy=Enemy(),
        hit_contexts=[HitContext(enemy_auras=('electro',))],
    )).damages[0]
    assert any(u.origin.source == 'weapon:lionsroar' and u.values.get('damage_bonus') == pytest.approx(0.20) for u in res_lion_electro.buff_usages)


def test_rainslasher_snapshot_live_in_battle():
    # 北斗元素爆发是锁面板的，但雨裁声明了 snapshot='live'，因此在命中时按实时附着生效。
    beidou = load_character('beidou')
    xingqiu = load_character('xingqiu')
    w_rain = load_weapon('rainslasher', refinement=1)
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=beidou, weapon=w_rain),
            PartyMember(character=xingqiu, weapon=load_weapon('favoniussword')),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),  # 挂水
            ActionCommand(action='normal_attack_1'),  # 触发北斗闪雷（水/雷附着）
            Wait(frames=30),
        ])],
        log_mode='full',
        seed=0,
    ))
    assert out.completed, out.error
    stormbreaker_hits = [
        e for e in out.logs
        if e.kind == 'damage' and e.actor == beidou.id and '闪雷' in e.details['skill']
    ]
    assert stormbreaker_hits
    assert all(
        any(u.get('origin', {}).get('source') == 'weapon:rainslasher' for u in hit.details.get('buff_usages', []))
        for hit in stormbreaker_hits
    )


def test_rainslasher_judges_auras_before_the_hit_reacts():
    # gcsim 先判断附着再结算反应：给无附着敌人挂雷的这一段不吃加成，下一段才有。
    beidou = load_character('beidou')
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=beidou, weapon=load_weapon('rainslasher', refinement=1))],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'), Wait(frames=30),
        ])],
        log_mode='full',
        seed=0,
    ))
    assert out.completed, out.error
    boosted = [
        any(u.get('origin', {}).get('source') == 'weapon:rainslasher' for u in e.details['buff_usages'])
        for e in out.logs if e.kind == 'damage'
    ]
    assert boosted == [False, True]


def test_auras_after_hit_falls_back_to_the_explicit_input():
    assert HitContext().auras_after_hit is None
    assert HitContext(enemy_auras=['cryo']).auras_after_hit == ['cryo']
    assert HitContext(enemy_auras=['cryo'], enemy_auras_after=[]).auras_after_hit == []
