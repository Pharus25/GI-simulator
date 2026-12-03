"""埃洛伊：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import json
import pathlib
import shutil
import pytest
from enka.enums.gi import Element
from pydantic import ValidationError

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    HitContext,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    Swap,
    TraceCollector,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.aloy import (
    CHARACTER_ID,
    DEFINITION,
    AloyHitInputs,
    AloyState,
    advance_a4_stack,
    aimed_shot,
    burst,
    cast_aimed_shot,
    cast_burst,
    cast_charged_attack,
    cast_high_plunge,
    cast_low_plunge,
    cast_normal_attack,
    cast_plunge_collision,
    cast_skill,
    charged_attack,
    chillwater_bomblet,
    expire,
    freeze_bomb,
    high_plunge,
    low_plunge,
    normal_attack,
    plunge_attack,
)
from gi_simulator.skills.shenhe.actions import cast_skill as shenhe_cast_skill

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'aloy'


def _member(constellation=0, ascension=6, level=None, buffs=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(
        character=load_character('aloy', level=lvl, ascension=ascension),
        constellation=constellation,
        buffs=buffs or [],
    )


def _request(action, *, constellation=0, ascension=6, state=None, party=None, caster_index=0, active_index=0,
             hit_contexts=None):
    return ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension)],
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        hit_contexts=hit_contexts,
    )


def test_registration_and_upstream_data(tmp_path):
    reg = character_registration('aloy')
    assert reg.key == 'aloy'
    assert reg.energy_max == 40
    assert reg.constellation_id == 6201
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)

    # 描述变化时校验失败
    broken = tmp_path / 'aloy_broken'
    shutil.copytree(FIXTURES, broken)
    c_path = broken / 'ChineseSimplified/constellations/aloy.json'
    c_data = json.loads(c_path.read_text(encoding='utf-8'))
    c_data['c1']['description'] = '已点亮的新命座'
    c_path.write_text(json.dumps(c_data, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(ValueError, match='c1 description changed'):
        validate(broken)


def test_action_builders_validation_and_talent_levels():
    assert len(normal_attack(1, level=10)) == 2
    assert len(normal_attack(2, level=10)) == 1
    assert len(normal_attack(3, level=10)) == 1
    assert len(normal_attack(4, level=10)) == 1
    assert aimed_shot(level=10).element == Element.NONE
    assert aimed_shot(level=10).damage_type == 'charged'
    assert charged_attack(level=10).element == Element.CRYO
    assert charged_attack(level=10).damage_type == 'charged'
    assert plunge_attack('collision', level=10).damage_type == 'plunge'
    assert plunge_attack('low', level=10).damage_type == 'plunge'
    assert plunge_attack('high', level=10).damage_type == 'plunge'
    assert freeze_bomb(level=10).element == Element.CRYO
    assert freeze_bomb(level=10).damage_type == 'skill'
    assert chillwater_bomblet(level=10).element == Element.CRYO
    assert chillwater_bomblet(level=10).damage_type == 'skill'
    assert burst(level=10).element == Element.CRYO
    assert burst(level=10).damage_type == 'burst'
    assert low_plunge(level=10).multiplier < high_plunge(level=10).multiplier

    with pytest.raises(ValueError):
        normal_attack(5, level=10)
    with pytest.raises(ValueError):
        cast_normal_attack(0)
    with pytest.raises(ValueError):
        plunge_attack('mid', level=10)
    with pytest.raises(ValueError):
        calculate_action(_request(DEFINITION.action('unknown_action', 10)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_charged_attack(hold=2)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_normal_attack(1, travel=-1)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_skill(bomblets=-1)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_skill(bomb_delay=-1)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_skill(travel=-1)))
    with pytest.raises(ValueError):
        expire(_request(cast_burst()), 'unknown')

    # 埃洛伊无命座加级，但响应队伍普攻/战技等级加成且封顶 15
    assert DEFINITION.talent_level('combat2', 10, 6, 'base') == 10
    assert DEFINITION.talent_level('combat3', 10, 6, 'base') == 10
    assert DEFINITION.talent_level('combat1', 10, 0, 'base', normal_bonus=1) == 11
    assert DEFINITION.talent_level('combat2', 10, 0, 'base', team_bonus=1) == 11
    assert DEFINITION.talent_level('combat2', 15, 0, 'base', team_bonus=1) == 15
    assert DEFINITION.talent_level('combat2', 10, 0, 'final', team_bonus=1) == 10


def test_coil_stacking_icd_a1_and_rushing_ice_explicit():
    aloy = _member()
    teammate = PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0)

    # 未命中不获得线圈、不触发突破一
    req_miss = _request(
        cast_skill(bomblets=0),
        party=[aloy, teammate],
        hit_contexts=[HitContext(hit=False)],
    )
    res_miss = calculate_action(req_miss)
    assert res_miss.character_states[CHARACTER_ID].coils == 0
    assert res_miss.applied_effects == []

    # 单次施放 skill(bomblets=2) 共 3 段伤害；因不自动推进 0.1 秒冷却，仅首段（冰尘弹）获得 1 层线圈并触发突破一
    req_e = _request(cast_skill(bomblets=2), party=[aloy, teammate])
    snapshot_before = req_e.model_dump_json()
    res_e = calculate_action(req_e)
    assert req_e.model_dump_json() == snapshot_before  # 输入请求未被修改
    assert len(res_e.damages) == 3
    state = res_e.character_states[CHARACTER_ID]
    assert state.coils == 1
    assert state.coil_icd_ready is False
    assert state.rushing_ice_active is False
    a1_self = next(e for e in res_e.applied_effects if e.effect_id == 'aloy.a1' and e.target_index == 0)
    a1_ally = next(e for e in res_e.applied_effects if e.effect_id == 'aloy.a1' and e.target_index == 1)
    assert a1_self.buff.attack_percent == pytest.approx(0.16)
    assert a1_ally.buff.attack_percent == pytest.approx(0.08)
    assert a1_self.duration == 10.0

    # 线圈 1/2/3 层的普攻增伤按战技等级结算，且不影响重击/战技/爆发
    cryo_cup = [Buff(name='冰杯', elemental_damage_bonus={Element.CRYO: 46.6})]
    aloy_cup = _member(buffs=cryo_cup)
    for stacks in (1, 2, 3):
        st = AloyState(coils=stacks, skill_level=10)
        res_n4 = calculate_action(_request(cast_normal_attack(4), party=[aloy_cup], state=st))
        bonus = DEFINITION.named_parameter(f'coil_na_bonus_{stacks}', 10) * 100.0
        expected_n4 = calculate_damage(SimulationRequest(
            character=aloy_cup.character,
            buffs=[*cryo_cup, Buff(name='expected_coil', damage_bonus=bonus, damage_types=['normal'])],
            skill=normal_attack(4, level=10)[0],
        ))
        assert res_n4.damages[0].expected == pytest.approx(expected_n4.expected)
        # 爆发不吃线圈普通攻击增伤
        res_q = calculate_action(_request(cast_burst(), party=[aloy_cup], state=st))
        expected_q = calculate_damage(SimulationRequest(
            character=aloy_cup.character, buffs=cryo_cup, skill=burst(level=10),
        ))
        assert res_q.damages[0].expected == pytest.approx(expected_q.expected)

    # 逐次刷新冷却并叠加至第 4 层 -> 清空线圈、进入冰驰并获得 1 层突破四（3.5% 冰伤）
    req = apply_action_result(req_e, res_e)
    for expected_coils in (2, 3):
        req = expire(req, 'coil_icd').model_copy(update={'action': cast_skill(bomblets=0)})
        res = calculate_action(req)
        assert res.character_states[CHARACTER_ID].coils == expected_coils
        assert res.character_states[CHARACTER_ID].rushing_ice_active is False
        req = apply_action_result(req, res)

    req = expire(req, 'coil_icd').model_copy(update={'action': cast_skill(bomblets=0)})
    res_4 = calculate_action(req)
    st4 = res_4.character_states[CHARACTER_ID]
    assert st4.coils == 0
    assert st4.rushing_ice_active is True
    assert st4.a4_stacks == 1
    assert any(ev.key == 'aloy.rushing_ice' and ev.duration == 10.0 for ev in res_4.state_events)

    # 冰驰期间再次命中冰尘弹不会获得线圈，也不触发突破一
    req_ri = expire(apply_action_result(req, res_4), 'coil_icd').model_copy(update={'action': cast_skill(bomblets=0)})
    res_ri_skill = calculate_action(req_ri)
    assert res_ri_skill.character_states[CHARACTER_ID].coils == 0
    assert res_ri_skill.applied_effects == []


def test_rushing_ice_infusion_a4_and_shenhe_hook_order():
    cryo_cup = [Buff(name='冰杯', elemental_damage_bonus={Element.CRYO: 46.6})]
    aloy = _member(buffs=cryo_cup)
    st = AloyState(rushing_ice_active=True, skill_level=10, a4_stacks=1)
    for _ in range(12):
        advance_a4_stack(st)
    assert st.a4_stacks == 10  # 封顶 10 层（35%）

    res_n4 = calculate_action(_request(cast_normal_attack(4), party=[aloy], state=st))
    ri_bonus = DEFINITION.named_parameter('rushing_ice_na_bonus', 10) * 100.0
    n4_cryo = normal_attack(4, level=10)[0].model_copy(update={'element': Element.CRYO})
    expected = calculate_damage(SimulationRequest(
        character=aloy.character,
        buffs=[
            *cryo_cup,
            Buff(name='ri', damage_bonus=ri_bonus, damage_types=['normal']),
            Buff(name='a4', elemental_damage_bonus={Element.CRYO: 35.0}),
        ],
        skill=n4_cryo,
    ))
    assert res_n4.damages[0].expected == pytest.approx(expected.expected)

    # 突破门槛：0 破无 A1/A4，1 破有 A1 无 A4
    req_a0 = _request(cast_skill(bomblets=0), ascension=0, state=AloyState(coils=3))
    res_a0 = calculate_action(req_a0)
    assert res_a0.applied_effects == []
    assert res_a0.character_states[CHARACTER_ID].rushing_ice_active is True
    assert res_a0.character_states[CHARACTER_ID].a4_stacks == 0

    req_a1 = _request(cast_skill(bomblets=0), ascension=1, state=AloyState(coils=3))
    res_a1 = calculate_action(req_a1)
    assert any(e.effect_id == 'aloy.a1' for e in res_a1.applied_effects)
    assert res_a1.character_states[CHARACTER_ID].a4_stacks == 0

    # 与申鹤联携：冰驰 before_hit(order=1) 须早于申鹤冰翎(order=45)，确保冰驰普攻吃到冰翎
    shenhe = PartyMember(character=load_character('shenhe', level=90, ascension=6), constellation=0)
    req_sh = ActionRequest(party=[shenhe, aloy], caster_index=0, active_index=0, action=shenhe_cast_skill())
    res_sh = calculate_action(req_sh)
    req_combo = apply_action_result(req_sh, res_sh).model_copy(update={
        'caster_index': 1,
        'active_index': 1,
        'action': cast_normal_attack(2),
        'character_states': {**res_sh.character_states, CHARACTER_ID: AloyState(rushing_ice_active=True, skill_level=10)},
    })
    res_combo = calculate_action(req_combo)
    assert any('冰翎' in u.name for u in res_combo.damages[0].buff_usages)

    # 到期清除冰驰与突破四，状态 JSON 往返与边界校验
    expired = expire(req_combo, 'rushing_ice')
    assert expired.character_states[CHARACTER_ID].rushing_ice_active is False
    assert expired.character_states[CHARACTER_ID].a4_stacks == 0
    assert AloyState.model_validate_json(st.model_dump_json()) == st
    assert AloyHitInputs.model_validate_json(AloyHitInputs(rushing_ice=True).model_dump_json()) == AloyHitInputs(
        rushing_ice=True,
    )
    with pytest.raises(ValidationError):
        AloyState(coils=4)
    with pytest.raises(ValidationError):
        AloyState(a4_stacks=11)


def test_trace_explainability_does_not_alter_damage():
    req = _request(cast_skill(bomblets=0), state=AloyState(coils=3))
    plain = calculate_action(req)
    collector = TraceCollector()
    traced = calculate_action(req, explanation=collector)
    assert traced.damages[0].expected == pytest.approx(plain.damages[0].expected)
    ids = {ev.mechanism_id for ev in collector.entries if ev.mechanism_id}
    assert {'character:aloy.skill', 'character:aloy.coil', 'character:aloy.a1', 'character:aloy.a4'} <= ids


def test_battle_rushing_ice_particles_a4_ramp_and_offfield_coil_clear():
    # 1. 施放 skill[bomblets=3]：第 25 帧冰尘弹产 5 颗冰微粒并获第 1 层线圈，第 31/37/43 帧冷冻炸弹叠满 4 层进入冰驰；
    #    冰驰退场不解除，持续 600 帧期间突破四每 60 帧叠层至 10 层，到期后普攻恢复物理；同种子确定性。
    def run_rushing_ice():
        return simulate_battle(BattleRequest(
            party=[
                PartyMember(character=load_character('aloy', level=90, ascension=6), constellation=0),
                PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0),
            ],
            equipment_states={'aloy': {'energy': 40}},
            rotations=[Rotation(steps=[
                ActionCommand(action='skill[bomblets=3]'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                Swap(actor='zhongli'),
                Wait(frames=120),
                Swap(actor='aloy'),
                ActionCommand(action='normal'),
                Wait(frames=350),
                ActionCommand(action='burst'),
                ActionCommand(action='normal'),
                Wait(frames=30),
            ])],
            damage_mode='expected', log_mode='full', seed=7,
        ))

    r1, r2 = run_rushing_ice(), run_rushing_ice()
    assert r1.completed and r1.total_damage == pytest.approx(r2.total_damage)

    particles = [log for log in r1.logs if log.kind == 'particles_spawn' and log.actor == CHARACTER_ID]
    assert len(particles) == 1
    assert particles[0].frame == 25
    assert particles[0].details['count'] == 5
    assert particles[0].details['element'] == 'cryo'

    dmg_logs = [log for log in r1.logs if log.kind == 'damage' and log.actor == CHARACTER_ID]
    skill_hits = [log for log in dmg_logs if log.details.get('action') == 'skill']
    assert [log.frame for log in skill_hits] == [25, 31, 37, 43]
    # 进入冰驰后（第 43 帧）N1/N2、切人回场后的 N1 均为冰伤，冰驰于第 643 帧到期，后续普攻恢复物理
    na_logs = [log for log in dmg_logs if str(log.details.get('action', '')).startswith('normal_attack_')]
    assert [log.details['element'] for log in na_logs[:4]] == ['cryo', 'cryo', 'cryo', 'cryo']
    assert na_logs[-1].details['element'] == 'none'
    # 爆发在第 643 帧前施放（第 619 帧锁定满层 10 层突破四），于第 719 帧（冰驰已到期后）仍以锁定面板命中
    burst_log = next(log for log in dmg_logs if log.details.get('action') == 'burst')
    assert burst_log.frame - burst_log.details['cast_frame'] == 100
    assert burst_log.frame > 643
    assert any(u['name'] == '强力攻击×10' for u in burst_log.details['buff_usages'])

    # 2. 自定义战技/瞄准参数（travel / bomblets / bomb_delay / hold）命中帧核对
    r_params = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('aloy', level=90, ascension=6), constellation=0)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[travel=8,bomblets=1,bomb_delay=12]'),
            ActionCommand(action='charged_attack[hold=0,travel=15]'),
            ActionCommand(action='charged_attack[hold=1,travel=15]'),
            Wait(frames=30),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    p_hits = [log for log in r_params.logs if log.kind == 'damage']
    assert [log.frame for log in p_hits[:2]] == [28, 46]  # 20+8, 20+8+12+6
    assert p_hits[2].details['element'] == 'none'
    assert p_hits[3].details['element'] == 'cryo'

    # 3. 退场满 30 秒（1800 帧）清除未转化的线圈；未满 30 秒回场则保留
    r_clear = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('aloy', level=90, ascension=6), constellation=0),
            PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[bomblets=1]'),  # 2 层线圈
            Swap(actor='zhongli'),
            Wait(frames=1860),
            Swap(actor='aloy'),
            ActionCommand(action='normal'),
            Wait(frames=40),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    last_na = [log for log in r_clear.logs if log.kind == 'damage' and log.actor == CHARACTER_ID][-1]
    assert not any('线圈' in u['name'] for u in last_na.details['buff_usages'])

    r_keep = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('aloy', level=90, ascension=6), constellation=0),
            PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[bomblets=1]'),  # 2 层线圈
            Swap(actor='zhongli'),
            Wait(frames=600),
            Swap(actor='aloy'),
            ActionCommand(action='normal'),
            Wait(frames=40),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    keep_na = [log for log in r_keep.logs if log.kind == 'damage' and log.actor == CHARACTER_ID][-1]
    assert any(u['name'] == '线圈×2' for u in keep_na.details['buff_usages'])
