"""神里绫人：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import copy
import json
import pathlib
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    HitContext,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    TraceCollector,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import Talents
from gi_simulator.skills.kamisatoayato import (
    CHARACTER_ID,
    DEFINITION,
    KamisatoayatoHitInputs,
    KamisatoayatoState,
    a4_energy_event,
    bloomwater_blade,
    c6_shunsuiken,
    cast_bloomwater_tick,
    cast_burst,
    cast_charged_attack,
    cast_high_plunge,
    cast_low_plunge,
    cast_normal_attack,
    cast_plunge_collision,
    cast_shunsuiken,
    cast_skill,
    charged_attack,
    expire,
    high_plunge,
    low_plunge,
    normal_attack,
    plunge_collision,
    shunsuiken,
    water_illusion,
)

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'kamisatoayato'


def _member(constellation=0, ascension=6, level=None, buffs=None, talents=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(
        character=load_character('kamisatoayato', level=lvl, ascension=ascension),
        constellation=constellation,
        buffs=buffs or [],
        talents=talents,
    )


def _request(action, *, constellation=0, ascension=6, state=None, party=None, caster_index=0, active_index=0,
             hit_contexts=None, hit=True, equipment_states=None, buffs=None, talents=None):
    return ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension, buffs=buffs, talents=talents)],
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        hit=hit,
        character_states={CHARACTER_ID: state} if state is not None else {},
        equipment_states=equipment_states or {},
        hit_contexts=hit_contexts,
    )


def test_registration_and_upstream_data(tmp_path):
    reg = character_registration('kamisatoayato')
    assert reg.key == 'kamisatoayato'
    assert reg.character_id == 10000066
    assert reg.energy_max == 80
    assert reg.constellation_id == 6601
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)

    # 破坏上游描述常量时校验必须明确报错
    broken = tmp_path / 'broken'
    (broken / 'ChineseSimplified/talents').mkdir(parents=True)
    (broken / 'ChineseSimplified/constellations').mkdir(parents=True)
    (broken / 'stats').mkdir(parents=True)
    for rel in (
        'ChineseSimplified/talents/kamisatoayato.json',
        'ChineseSimplified/constellations/kamisatoayato.json',
        'stats/talents.json',
    ):
        (broken / rel).write_text((FIXTURES / rel).read_text(encoding='utf-8'), encoding='utf-8')
    c_path = broken / 'ChineseSimplified/constellations/kamisatoayato.json'
    c_data = json.loads(c_path.read_text(encoding='utf-8'))
    c_data['c6']['description'] = '修改后的描述'
    c_path.write_text(json.dumps(c_data, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(ValueError, match='c6 description changed'):
        validate(broken)


def test_action_builders_and_talent_upgrades():
    assert len(normal_attack(1, level=10)) == 1
    assert len(normal_attack(4, level=10)) == 2
    assert len(normal_attack(5, level=10)) == 1
    assert charged_attack(level=10).damage_type == 'charged'
    assert plunge_collision(level=10).damage_type == 'plunge'
    assert low_plunge(level=10).damage_type == 'plunge'
    assert high_plunge(level=10).damage_type == 'plunge'

    for step in (1, 2, 3):
        s = shunsuiken(step, level=10)
        assert s.element == Element.HYDRO
        assert s.damage_type == 'normal'
    assert water_illusion(level=10).element == Element.HYDRO
    assert water_illusion(level=10).damage_type == 'skill'
    assert bloomwater_blade(level=10).element == Element.HYDRO
    assert bloomwater_blade(level=10).damage_type == 'burst'
    c6_s = c6_shunsuiken()
    assert c6_s.element == Element.HYDRO
    assert c6_s.damage_type == 'normal'
    assert c6_s.multiplier == pytest.approx(4.5)

    # C3 提升战技 3 级，C5 提升爆发 3 级，封顶 15 级，最终等级不重复加级
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 13, 3, 'base') == 15
    assert DEFINITION.talent_level('combat2', 10, 3, 'final') == 10
    assert DEFINITION.talent_level('combat3', 10, 5, 'base') == 13
    assert DEFINITION.talent_level('combat3', 10, 5, 'final') == 10

    with pytest.raises(ValueError):
        normal_attack(6, level=10)
    with pytest.raises(ValueError):
        shunsuiken(4, level=10)
    with pytest.raises(ValueError):
        calculate_action(_request(DEFINITION.action('unknown_action', 10)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_shunsuiken(1)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_skill(illusion_delay=-1)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_low_plunge(collision=2)))


def test_skill_a1_illusion_and_forbidden_actions():
    # 突破零：施放战技进入泷廻鉴花，0 层浪闪，生成水影追击
    req0 = _request(cast_skill(), ascension=0)
    before = copy.deepcopy(req0.model_dump(mode='json'))
    res0 = calculate_action(req0)
    assert req0.model_dump(mode='json') == before  # 输入不被修改
    assert res0.character_states[CHARACTER_ID].skill_active is True
    assert res0.character_states[CHARACTER_ID].namisen_stacks == 0
    assert len(res0.followups) == 1
    assert res0.followups[0].skill.source.key == 'water_illusion'

    # 突破一：施放战技立即获 2 层浪闪；水影破裂（即使未命中）叠至上限 4 层
    req1 = _request(cast_skill(), ascension=1)
    res1 = calculate_action(req1)
    assert res1.character_states[CHARACTER_ID].namisen_stacks == 2
    req1 = apply_action_result(req1, res1)
    # 泷廻鉴花期间禁止重击和下落攻击
    with pytest.raises(ValueError, match='charged_attack'):
        calculate_action(req1.model_copy(update={'action': cast_charged_attack()}))
    with pytest.raises(ValueError, match='low_plunge'):
        calculate_action(req1.model_copy(update={'action': cast_low_plunge()}))

    # 水影未命中也破裂并满层
    followup_req = make_followup_request(req1, res1.followups[0]).model_copy(update={'hit': False})
    followup_res = calculate_action(followup_req)
    assert followup_res.damages == []
    assert followup_res.character_states[CHARACTER_ID].namisen_stacks == 4


def test_namisen_flat_damage_icd_and_c2_hp_bonus():
    # 独立算式验证浪闪基础伤害加成与二命 3 层起 +50% 生命值上限
    member_c2 = _member(constellation=2, ascension=6, talents=Talents(normal=10, skill=10, burst=10))
    # 2 层浪闪（不触发二命 +50% HP）
    state2 = KamisatoayatoState(skill_active=True, skill_level=10, namisen_stacks=2)
    req2 = _request(cast_shunsuiken(1), party=[member_c2], state=state2)
    hp_2 = resolve_member_stats(req2, 0)['hp']
    res2 = calculate_action(req2)
    hp_ratio = DEFINITION.named_parameter('namisen_hp_ratio', 10)
    expected_2 = calculate_damage(SimulationRequest(
        character=member_c2.character,
        skill=shunsuiken(1, level=10, level_mode='final'),
        additive_base_damage=hp_2 * hp_ratio * 2,
    )).expected
    assert res2.damages[0].expected == pytest.approx(expected_2)
    # 命中后叠至 3 层，并进入 0.1 秒间隔
    st_after = res2.character_states[CHARACTER_ID]
    assert st_after.namisen_stacks == 3
    assert st_after.namisen_icd_ready is False

    # 间隔内再次命中不叠层
    req_icd = apply_action_result(req2, res2).model_copy(update={'action': cast_shunsuiken(2)})
    res_icd = calculate_action(req_icd)
    assert res_icd.character_states[CHARACTER_ID].namisen_stacks == 3

    # 到期后达到 3 层：二命 +50% 生命值上限生效，且可继续叠至 5 层
    req_ready = expire(apply_action_result(req_icd, res_icd), 'namisen_icd')
    hp_3 = resolve_member_stats(req_ready, 0)['hp']
    assert hp_3 == pytest.approx(hp_2 * 1.5)
    res3 = calculate_action(req_ready.model_copy(update={'action': cast_shunsuiken(3)}))
    expected_3 = calculate_damage(SimulationRequest(
        character=member_c2.character,
        skill=shunsuiken(3, level=10, level_mode='final'),
        buffs=[Buff(name='c2', hp_percent=50.0)],
        additive_base_damage=hp_3 * hp_ratio * 3,
    )).expected
    assert res3.damages[0].expected == pytest.approx(expected_3)
    assert res3.character_states[CHARACTER_ID].namisen_stacks == 4

    # 未命中不叠层
    req_miss = expire(apply_action_result(req_ready, res3), 'namisen_icd').model_copy(
        update={'action': cast_shunsuiken(1), 'hit': False}
    )
    res_miss = calculate_action(req_miss)
    assert res_miss.character_states[CHARACTER_ID].namisen_stacks == 4


def test_c1_and_c6_explicit_rules():
    # 一命：对 ≤50% 血量敌人瞬水剑 +40% 伤害，不影响水影与水花剑
    state_on = KamisatoayatoState(skill_active=True, skill_level=10, namisen_stacks=0, c1_enemy_below_half=True)
    state_off = KamisatoayatoState(skill_active=True, skill_level=10, namisen_stacks=0, c1_enemy_below_half=False)
    dmg_on = calculate_action(_request(cast_shunsuiken(1), constellation=1, state=state_on)).damages[0].expected
    dmg_off = calculate_action(_request(cast_shunsuiken(1), constellation=1, state=state_off)).damages[0].expected
    assert dmg_on == pytest.approx(dmg_off * 1.4)

    # 水影不吃一命
    req_ill_on = _request(water_illusion(level=10, level_mode='final'), constellation=1, state=state_on)
    req_ill_off = _request(water_illusion(level=10, level_mode='final'), constellation=1, state=state_off)
    assert calculate_action(req_ill_on).damages[0].expected == pytest.approx(
        calculate_action(req_ill_off).damages[0].expected
    )

    # 六命：施放战技后首次瞬水剑命中触发 2 次 450% 攻击力额外瞬水剑（吃一命，不吃浪闪）
    req = _request(cast_skill(), constellation=6)
    res = calculate_action(req)
    req = apply_action_result(req, res)
    assert req.character_states[CHARACTER_ID].c6_ready is True

    # 首次瞬水剑未命中不消耗 c6_ready
    miss_res = calculate_action(req.model_copy(update={'action': cast_shunsuiken(1), 'hit': False}))
    assert miss_res.character_states[CHARACTER_ID].c6_ready is True
    assert miss_res.followups == []

    # 命中触发 2 次额外瞬水剑并消耗 c6_ready
    hit_res = calculate_action(req.model_copy(update={'action': cast_shunsuiken(1)}))
    assert hit_res.character_states[CHARACTER_ID].c6_ready is False
    assert len(hit_res.followups) == 2
    assert all(f.skill.source.key == 'c6_shunsuiken' for f in hit_res.followups)

    # 验证六命额外瞬水剑不吃浪闪（即使满 5 层），且吃一命
    req_after = apply_action_result(req, hit_res)
    req_after.character_states[CHARACTER_ID].namisen_stacks = 5
    f_req = make_followup_request(req_after, hit_res.followups[0])
    f_dmg = calculate_action(f_req).damages[0].expected
    member_c6 = req_after.party[0]
    expected_c6 = calculate_damage(SimulationRequest(
        character=member_c6.character,
        skill=c6_shunsuiken(level=1, level_mode='final'),
    )).expected
    assert f_dmg == pytest.approx(expected_c6)

    req_after.character_states[CHARACTER_ID].c1_enemy_below_half = True
    f_dmg_c1 = calculate_action(make_followup_request(req_after, hit_res.followups[0])).damages[0].expected
    assert f_dmg_c1 == pytest.approx(expected_c6 * 1.4)


def test_burst_and_a4_explicit():
    ayato = _member(constellation=4, ascension=6, talents=Talents(normal=10, skill=10, burst=10))
    teammate = PartyMember(character=load_character('zhongli', level=90, ascension=6))
    req = _request(cast_burst(), party=[ayato, teammate], caster_index=0, active_index=0)
    res = calculate_action(req)
    assert res.character_states[CHARACTER_ID].burst_active is True
    assert res.character_states[CHARACTER_ID].c4_active is True
    assert len(res.periodic_effects) == 1
    assert res.periodic_effects[0].snapshot is True

    # 切队友上场后水花剑单跳给当前场上队友（index=1）施加 +20% 普攻增伤（1.5 秒）
    req2 = apply_action_result(req, res).model_copy(update={'active_index': 1, 'action': cast_bloomwater_tick()})
    res2 = calculate_action(req2)
    assert len(res2.damages) == 1
    buff_eff = next(e for e in res2.applied_effects if e.effect_id == 'kamisatoayato.burst_buff')
    assert buff_eff.target_index == 1
    assert buff_eff.duration == pytest.approx(1.5)
    assert buff_eff.buff.damage_bonus == pytest.approx(0.20)
    assert buff_eff.buff.damage_types == ['normal']

    # 突破四：后台低能量恢复 2 点，前台或 ≥40 点不恢复
    req_off_low = _request(
        cast_normal_attack(1), party=[ayato, teammate], caster_index=0, active_index=1,
        equipment_states={CHARACTER_ID: {'energy': 38.0}},
    )
    ev = a4_energy_event(req_off_low)
    assert ev is not None and ev.amount == pytest.approx(2.0)

    req_off_high = _request(
        cast_normal_attack(1), party=[ayato, teammate], caster_index=0, active_index=1,
        equipment_states={CHARACTER_ID: {'energy': 40.0}},
    )
    assert a4_energy_event(req_off_high) is None
    req_on_low = _request(
        cast_normal_attack(1), party=[ayato, teammate], caster_index=0, active_index=0,
        equipment_states={CHARACTER_ID: {'energy': 10.0}},
    )
    assert a4_energy_event(req_on_low) is None


def test_state_and_hit_input_roundtrip_and_trace_parity():
    state = KamisatoayatoState(skill_active=True, namisen_stacks=4, burst_active=True, burst_ticks=7, c4_active=True)
    assert KamisatoayatoState.model_validate_json(state.model_dump_json()) == state
    hit_in = KamisatoayatoHitInputs(namisen_stacks=3)
    assert KamisatoayatoHitInputs.model_validate_json(hit_in.model_dump_json()) == hit_in

    req = _request(cast_shunsuiken(2), constellation=2, state=KamisatoayatoState(skill_active=True, namisen_stacks=3))
    plain = calculate_action(req)
    collector = TraceCollector()
    traced = calculate_action(req, explanation=collector)
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)
    ids = {entry.mechanism_id for entry in collector.entries if entry.mechanism_id}
    assert 'character:kamisatoayato.namisen' in ids


def test_timed_battle_shunsuiken_c4_c6_a4_and_determinism():
    def run_battle(cons=0, seed=7):
        return simulate_battle(BattleRequest(
            party=[
                PartyMember(character=load_character('kamisatoayato', level=90, ascension=6), constellation=cons),
                PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=6),
            ],
            equipment_states={'kamisatoayato': {'energy': 80}, 'bennett': {'energy': 60}},
            rotations=[Rotation(steps=[
                ActionCommand(action='burst'),
                Swap(actor='bennett'),
                ActionCommand(action='burst'),
                Swap(actor='kamisatoayato'),
                ActionCommand(action='skill'),
                *[ActionCommand(action='normal') for _ in range(15)],
                Swap(actor='bennett'),
                Wait(frames=660),
            ])],
            damage_mode='expected', log_mode='full', seed=seed,
        ))

    r0_a = run_battle(cons=0, seed=7)
    r0_b = run_battle(cons=0, seed=7)
    assert r0_a.completed
    assert r0_a.total_damage == pytest.approx(r0_b.total_damage)
    assert r0_a.duration_frames == r0_b.duration_frames

    # 验证瞬水剑 3 段循环、不被班尼特六命覆盖为火元素、水影破裂、水花剑多跳与退场后突破四回能
    dmgs = [e for e in r0_a.logs if e.kind == 'damage' and e.actor == CHARACTER_ID]
    shun_dmgs = [e for e in dmgs if '瞬水剑' in e.details['skill']]
    assert len(shun_dmgs) == 15
    assert all(e.details['element'] == 'hydro' for e in shun_dmgs)
    assert any('水影' in e.details['skill'] for e in dmgs)
    bloom_dmgs = [e for e in dmgs if '水花剑' in e.details['skill']]
    assert len(bloom_dmgs) >= 12  # 每 3 跳必中 1 次，36 跳至少 12 次
    # 退场后状态已清除
    assert r0_a.final_state['characters'][str(CHARACTER_ID)]['skill_active'] is False
    # 施放爆发后能量归零，后台触发突破四恢复能量
    a4_logs = [e for e in r0_a.logs if e.kind == 'energy' and e.actor == CHARACTER_ID and e.details.get('reason') == '神里流·破月渐盈']
    assert len(a4_logs) >= 1

    # 四命攻速缩短瞬水剑耗时（15 刀每刀从 23 帧缩至 21 帧）
    r4 = run_battle(cons=4, seed=7)
    assert r4.completed
    assert r4.duration_frames < r0_a.duration_frames

    # 六命触发 2 次额外瞬水剑（分别在首刀命中后 +20 / +22 帧）
    r6 = run_battle(cons=6, seed=7)
    assert r6.completed
    c6_hits = [e for e in r6.logs if e.kind == 'damage' and e.details['skill'] == '滥觞无底·瞬水剑']
    assert len(c6_hits) == 2
    first_shun = next(e for e in r6.logs if e.kind == 'damage' and e.actor == CHARACTER_ID and '一段瞬水剑' in e.details['skill'])
    assert c6_hits[0].frame == first_shun.frame + 20
    assert c6_hits[1].frame == first_shun.frame + 22
