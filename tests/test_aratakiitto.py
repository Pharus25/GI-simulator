"""荒泷一斗：数据校验、单段与完整动作、乱神之怪力与逆袈裟、阿丑、怒目鬼王、突破、命座与按帧战斗验收测试。"""
from pathlib import Path
import json
import shutil
import pytest
from enka.enums.gi import Element
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import ARATAKIITTO
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.aratakiitto import (
    AratakiittoInputs,
    AratakiittoState,
    CHARACTER_ID,
    DEFINITION,
    ENERGY_MAX,
    MECHANISMS,
    advance_c1,
    cast_burst,
    cast_charged_attack,
    cast_high_plunge,
    cast_low_plunge,
    cast_normal_attack,
    cast_plunge_collision,
    cast_skill,
    cast_skill_hold,
    end_burst,
    high_plunge,
    kesagiri_combo_slash,
    kesagiri_final_slash,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    saichimonji_slash,
    skill_damage,
    ushi_exit,
    ushi_take_damage,
)
from gi_simulator.skills.aratakiitto.definition import (
    A4_DEF_RATIO,
    BURST_DURATION_FRAMES,
    C1_INITIAL_DELAY_FRAMES,
    C1_TICK_OFFSETS,
    C2_DELAY_FRAMES,
    C4_ATK_BONUS,
    C4_DEF_BONUS,
    C6_CRIT_DAMAGE,
    USHI_DURATION_FRAMES,
)
from gi_simulator.skills.bennett.actions import cast_burst as bennett_cast_burst, cast_field_tick as bennett_field_tick

FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'aratakiitto'


def _itto(constellation: int = 0, ascension: int = 6, *, level: int = 90, buffs: list | None = None,
          talents: dict | None = None) -> PartyMember:
    return PartyMember(
        character=load_character('aratakiitto', level=level, ascension=ascension),
        constellation=constellation,
        buffs=buffs or [],
        talents=talents,
    )


def _geo_teammate(key: str = 'zhongli') -> PartyMember:
    return PartyMember(character=load_character(key, level=90, ascension=6))


def _non_geo_teammate(key: str = 'bennett', constellation: int = 6) -> PartyMember:
    return PartyMember(character=load_character(key, level=90, ascension=6), constellation=constellation)


# ---- 1. 身份、上游数据与固定 fixture 校验 ------------------------------------------------

def test_registration_and_upstream_data():
    registration = character_registration('aratakiitto')
    assert registration.character_id == ARATAKIITTO.character_id == CHARACTER_ID == 10000057
    assert registration.constellation_id == 5701
    assert registration.energy_max == ENERGY_MAX == 70
    assert registration.state_model.endswith(':AratakiittoState')
    assert registration.input_model.endswith(':AratakiittoInputs')
    resolve(registration.validate_data)(None)
    resolve(registration.validate_data)(FIXTURE)


def test_validation_rejects_modified_upstream_fixture(tmp_path):
    copied = tmp_path / 'aratakiitto'
    shutil.copytree(FIXTURE, copied)
    path = copied / 'ChineseSimplified' / 'constellations' / 'aratakiitto.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    data['c6']['description'] = data['c6']['description'].replace('70%', '60%')
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    validator = resolve(character_registration('aratakiitto').validate_data)
    with pytest.raises(ValueError, match='c6 description changed'):
        validator(copied)


# ---- 2. 单段倍率、手算对照与非法动作校验 ------------------------------------------------

def test_single_hit_components_and_independent_formula():
    char = load_character('aratakiitto', level=90, ascension=6)
    enemy = Enemy(level=90)
    stats = resolve_member_stats(ActionRequest(party=[_itto()], action=cast_skill()), 0)

    # 独立手算：基础区 * 增伤(1.0) * 暴击期望 * 防御区(190/(190+190)=0.5) * 抗性区(0.9)
    crit_exp = 1 + stats['crit_rate'] * stats['crit_damage']
    def_mult = (90 + 100) / ((90 + 100) + (90 + 100))
    res_mult = 0.9

    for fn, comp_key, dmg_type, elem in (
        (normal_attack_1, 'normal_attack_1', 'normal', Element.NONE),
        (normal_attack_2, 'normal_attack_2', 'normal', Element.NONE),
        (normal_attack_3, 'normal_attack_3', 'normal', Element.NONE),
        (normal_attack_4, 'normal_attack_4', 'normal', Element.NONE),
        (saichimonji_slash, 'saichimonji_slash', 'charged', Element.NONE),
        (kesagiri_combo_slash, 'kesagiri_combo_slash', 'charged', Element.NONE),
        (kesagiri_final_slash, 'kesagiri_final_slash', 'charged', Element.NONE),
        (plunge_collision, 'plunge_collision', 'plunge', Element.NONE),
        (low_plunge, 'low_plunge', 'plunge', Element.NONE),
        (high_plunge, 'high_plunge', 'plunge', Element.NONE),
        (skill_damage, 'skill', 'skill', Element.GEO),
    ):
        skill = fn(level=10)
        assert skill.damage_type == dmg_type
        assert skill.element == elem
        result = calculate_damage(SimulationRequest(character=char, skill=skill, enemy=enemy))
        expected = stats['attack'] * skill.multiplier * crit_exp * def_mult * res_mult
        assert result.expected == pytest.approx(expected, rel=1e-9), comp_key

    with pytest.raises(ValueError):
        cast_normal_attack(5)
    with pytest.raises(ValueError, match='Unsupported Arataki Itto action'):
        calculate_action(ActionRequest(party=[_itto()], action=DEFINITION.action('invalid_key')))


# ---- 3. 乱神之怪力、重击形态切换与突破四 ------------------------------------------------

def test_normal_stack_gain_and_miss_behavior():
    req = ActionRequest(party=[_itto()], action=cast_normal_attack(1))
    # 非爆发期间 N1 命中不产层，N2 +1，N3 0，N4 +2
    for step, expected_stacks in ((1, 0), (2, 1), (3, 1), (4, 3)):
        req = req.model_copy(update={'action': cast_normal_attack(step)})
        res = calculate_action(req)
        assert res.character_states[CHARACTER_ID].stacks == expected_stacks
        req = apply_action_result(req, res)

    # 未命中（hit=False）不产层
    miss_req = req.model_copy(update={'action': cast_normal_attack(4), 'hit': False})
    miss_res = calculate_action(miss_req)
    assert miss_res.character_states[CHARACTER_ID].stacks == 3

    # 上限 5 层
    for _ in range(3):
        req = req.model_copy(update={'action': cast_normal_attack(4)})
        req = apply_action_result(req, calculate_action(req))
    assert req.character_states[CHARACTER_ID].stacks == 5


def test_charged_attack_branching_and_a4_defense_scaling():
    # 0 层 -> 左一文字斩，不触发突破四
    req0 = ActionRequest(party=[_itto(ascension=6)], action=cast_charged_attack())
    res0 = calculate_action(req0)
    assert res0.damages[0].breakdown.skill_multiplier == pytest.approx(saichimonji_slash().multiplier)
    assert res0.damages[0].breakdown.additive_base_damage == 0.0
    assert res0.character_states[CHARACTER_ID].slash_state == 'saichi'
    assert res0.character_states[CHARACTER_ID].a1_stacks == 0

    # 3 层 -> 连斩(左, 3->2, a1=1) -> 连斩(右, 2->1, a1=2) -> 终结(1->0)
    req = ActionRequest(
        party=[_itto(ascension=6)],
        character_states={CHARACTER_ID: AratakiittoState(stacks=3)},
        action=cast_charged_attack(),
    )
    stats = resolve_member_stats(req, 0)
    a4_flat = stats['defense'] * A4_DEF_RATIO
    crit_exp = 1 + stats['crit_rate'] * stats['crit_damage']
    scale = crit_exp * (190 / (190 + 210)) * 0.9

    r1 = calculate_action(req)
    assert r1.damages[0].breakdown.skill_multiplier == pytest.approx(kesagiri_combo_slash().multiplier)
    assert r1.damages[0].breakdown.additive_base_damage == pytest.approx(a4_flat, rel=1e-9)
    assert r1.character_states[CHARACTER_ID].slash_state == 'left'
    assert r1.character_states[CHARACTER_ID].stacks == 2
    assert r1.character_states[CHARACTER_ID].a1_stacks == 1
    expected_combo = (stats['attack'] * kesagiri_combo_slash().multiplier + a4_flat) * scale
    assert r1.damages[0].expected == pytest.approx(expected_combo, rel=1e-9)

    # 突破低于 4 阶时不触发赤鬼之血
    req_low_asc = ActionRequest(
        party=[_itto(ascension=3, level=60)],
        character_states={CHARACTER_ID: AratakiittoState(stacks=2)},
        action=cast_charged_attack(),
    )
    stats_low = resolve_member_stats(req_low_asc, 0)
    r_low = calculate_action(req_low_asc)
    def_mult_low = (60 + 100) / ((60 + 100) + (110 + 100))
    expected_no_a4 = (stats_low['attack'] * kesagiri_combo_slash().multiplier) * (1 + stats_low['crit_rate'] * stats_low['crit_damage']) * def_mult_low * 0.9
    assert r_low.damages[0].breakdown.additive_base_damage == 0.0
    assert r_low.damages[0].expected == pytest.approx(expected_no_a4, rel=1e-9)

    req = apply_action_result(req, r1).model_copy(update={'action': cast_charged_attack()})
    r2 = calculate_action(req)
    assert r2.character_states[CHARACTER_ID].slash_state == 'right'
    assert r2.character_states[CHARACTER_ID].stacks == 1
    assert r2.character_states[CHARACTER_ID].a1_stacks == 2

    req = apply_action_result(req, r2).model_copy(update={'action': cast_charged_attack()})
    r3 = calculate_action(req)
    assert r3.damages[0].breakdown.skill_multiplier == pytest.approx(kesagiri_final_slash().multiplier)
    assert r3.damages[0].breakdown.additive_base_damage == pytest.approx(a4_flat, rel=1e-9)
    assert r3.character_states[CHARACTER_ID].slash_state == 'final'
    assert r3.character_states[CHARACTER_ID].stacks == 0
    expected_final = (stats['attack'] * kesagiri_final_slash().multiplier + a4_flat) * scale
    assert r3.damages[0].expected == pytest.approx(expected_final, rel=1e-9)


# ---- 4. 元素战技（阿丑）、元素爆发（怒目鬼王、锁面板、不可覆盖附魔）与命座 C1–C6 --------

def test_skill_ushi_lifecycle_and_param_validation():
    req = ActionRequest(party=[_itto(buffs=[Buff(name='岩伤测试', elemental_damage_bonus={Element.GEO: 50.0})])], action=cast_skill())
    res = calculate_action(req)
    assert res.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.5)
    assert res.character_states[CHARACTER_ID].stacks == 1
    assert res.character_states[CHARACTER_ID].ushi_active is True

    # 阿丑受击 +1，阿丑离开 +1
    req = apply_action_result(req, res)
    req = ushi_take_damage(req)
    assert req.character_states[CHARACTER_ID].stacks == 2
    req = ushi_exit(req)
    assert req.character_states[CHARACTER_ID].stacks == 3
    assert req.character_states[CHARACTER_ID].ushi_active is False

    # 场上已有阿丑时重新施放（长按）：旧阿丑顶替离开 +1 且新阿丑命中 +1
    req = ActionRequest(
        party=[_itto()],
        character_states={CHARACTER_ID: AratakiittoState(stacks=1, ushi_active=True)},
        action=cast_skill_hold(travel=10, ushihit=2),
    )
    res2 = calculate_action(req)
    assert res2.character_states[CHARACTER_ID].stacks == 3
    assert res2.character_states[CHARACTER_ID].ushi_active is True

    with pytest.raises(ValueError, match='travel'):
        calculate_action(ActionRequest(party=[_itto()], action=cast_skill(travel=-1)))
    with pytest.raises(ValueError, match='ushihit'):
        calculate_action(ActionRequest(party=[_itto()], action=cast_skill(ushihit=4)))


def test_burst_def_snapshot_and_unoverridable_geo_infusion():
    # 先由六命班尼特开鼓舞领域（火附魔 + 15% 火伤），再切荒泷一斗开大
    def_buff = Buff(name='临时防御', defense_percent=50.0)
    geo_probe = Buff(name='岩伤探针', elemental_damage_bonus={Element.GEO: 100.0})
    itto = _itto(constellation=0, buffs=[def_buff, geo_probe])
    bennett = _non_geo_teammate('bennett', constellation=6)
    req = ActionRequest(party=[itto, bennett], caster_index=1, active_index=1, action=bennett_cast_burst())
    req = apply_action_result(req, calculate_action(req))
    # 切一斗站场并结算一次鼓舞领域判定，使六命火附魔与 +15% 火伤生效
    req = req.model_copy(update={'caster_index': 1, 'active_index': 0, 'action': bennett_field_tick()})
    req = apply_action_result(req, calculate_action(req))

    # 切回一斗施放爆发，记录施放瞬间防御力
    req_q = req.model_copy(update={'caster_index': 0, 'active_index': 0, 'action': cast_burst(prestack=1)})
    def_at_cast = resolve_member_stats(req_q, 0)['defense']
    ratio = DEFINITION.named_parameter('burst_def_to_atk', 10)
    res_q = calculate_action(req_q)
    st = res_q.character_states[CHARACTER_ID]
    assert st.burst_active is True
    assert st.stacks == 1  # prestack=1
    assert st.burst_flat_attack == pytest.approx(def_at_cast * ratio, rel=1e-9)

    # 施放后移除临时防御 Buff，爆发锁定的攻击力保持不变
    req_after = apply_action_result(req_q, res_q)
    stripped_party = list(req_after.party)
    stripped_party[0] = stripped_party[0].model_copy(update={'buffs': [b for b in stripped_party[0].buffs if getattr(b, 'name', '') != '临时防御']})
    req_after = req_after.model_copy(update={'party': stripped_party})
    assert resolve_member_stats(req_after, 0)['defense'] < def_at_cast
    assert req_after.character_states[CHARACTER_ID].burst_flat_attack == pytest.approx(def_at_cast * ratio, rel=1e-9)

    # 怒目鬼王期间：普攻、重击、下落均吃 100% 岩伤探针（不被班尼特 6 命火附魔覆盖），且 N1 命中 +1 层
    for act in (cast_normal_attack(1), cast_normal_attack(3), cast_charged_attack(), cast_high_plunge(collision=1)):
        res_hit = calculate_action(req_after.model_copy(update={'action': act}))
        assert all(d.breakdown.damage_bonus_multiplier == pytest.approx(2.0) for d in res_hit.damages)
    res_n1 = calculate_action(req_after.model_copy(update={'action': cast_normal_attack(1)}))
    assert res_n1.character_states[CHARACTER_ID].stacks == 2

    # 结束怒目鬼王后恢复物理（受班尼特 6 命附魔影响变为火元素，不再吃 100% 岩伤探针，吃 15% 火伤）
    req_ended = end_burst(req_after)
    assert req_ended.character_states[CHARACTER_ID].burst_active is False
    assert req_ended.character_states[CHARACTER_ID].burst_flat_attack == 0.0
    res_post = calculate_action(req_ended.model_copy(update={'action': cast_normal_attack(1)}))
    assert res_post.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.15)


def test_constellations_c1_through_c6_explicit():
    # C1：爆发直接 +2 层，advance_c1 推进后续层数
    req_c1 = ActionRequest(party=[_itto(constellation=1)], action=cast_burst())
    res_c1 = calculate_action(req_c1)
    assert res_c1.character_states[CHARACTER_ID].stacks == 2
    req_c1 = apply_action_result(req_c1, res_c1)
    assert advance_c1(req_c1, 3).character_states[CHARACTER_ID].stacks == 5

    # C2：1/2/3/4 名岩角色分别恢复 6/12/18/18 能量（上限 3 名）
    for extra_geos, expected_energy in ((0, 6.0), (1, 12.0), (2, 18.0), (3, 18.0)):
        geo_keys = ('zhongli', 'albedo', 'navia')[:extra_geos]
        party = [_itto(constellation=2), *(_geo_teammate(k) for k in geo_keys)]
        res_c2 = calculate_action(ActionRequest(party=party, action=cast_burst()))
        assert sum(e.amount for e in res_c2.energy_events) == pytest.approx(expected_energy)

    # C3/C5：战技与爆发天赋等级 +3
    assert DEFINITION.action_level(ActionRequest(party=[_itto(constellation=3)], action=cast_skill()), 'combat2') == 13
    assert DEFINITION.action_level(ActionRequest(party=[_itto(constellation=5)], action=cast_burst()), 'combat3') == 13

    # C4：怒目鬼王结束时全队防御 +20%、攻击 +20%，持续 10 秒，且只触发一次
    req_c4 = ActionRequest(party=[_itto(constellation=4), _geo_teammate('albedo')], action=cast_burst())
    req_c4 = apply_action_result(req_c4, calculate_action(req_c4))
    req_c4_end = end_burst(req_c4)
    for idx in (0, 1):
        eff = next(e for e in req_c4_end.party[idx].buffs if getattr(e, 'effect_id', '') == 'aratakiitto.c4')
        assert eff.duration == 10.0
        assert eff.buff.attack_percent == pytest.approx(C4_ATK_BONUS / 100)
        assert eff.buff.defense_percent == pytest.approx(C4_DEF_BONUS / 100)
    assert req_c4_end.character_states[CHARACTER_ID].c4_pending is False

    # C6：重击暴击伤害 +70%（含左一文字斩），且 c6_preserve_stack=True 时仅剩 1 层仍打连斩且不消耗层数
    req_c0_saichi = ActionRequest(party=[_itto(constellation=0)], action=cast_charged_attack())
    req_c6_saichi = ActionRequest(party=[_itto(constellation=6)], action=cast_charged_attack())
    s0 = resolve_member_stats(req_c0_saichi, 0)
    d0 = calculate_action(req_c0_saichi).damages[0].expected
    d6 = calculate_action(req_c6_saichi).damages[0].expected
    expected_ratio = (1 + s0['crit_rate'] * (s0['crit_damage'] + C6_CRIT_DAMAGE / 100)) / (1 + s0['crit_rate'] * s0['crit_damage'])
    assert d6 / d0 == pytest.approx(expected_ratio, rel=1e-9)

    req_c6_keep = ActionRequest(
        party=[_itto(constellation=6)],
        character_states={CHARACTER_ID: AratakiittoState(stacks=1)},
        character_inputs={CHARACTER_ID: AratakiittoInputs(c6_preserve_stack=True)},
        action=cast_charged_attack(),
    )
    res_keep = calculate_action(req_c6_keep)
    assert res_keep.damages[0].breakdown.skill_multiplier == pytest.approx(kesagiri_combo_slash().multiplier)
    assert res_keep.character_states[CHARACTER_ID].stacks == 1
    assert res_keep.character_states[CHARACTER_ID].slash_state == 'left'


# ---- 5. 状态不可变性、JSON 往返与可解释性 ----------------------------------------------

def test_immutability_serialization_and_trace_provenance():
    state = AratakiittoState(stacks=3, burst_active=True, burst_level=13, burst_flat_attack=1500.0, slash_state='left', a1_stacks=2)
    assert AratakiittoState.model_validate_json(state.model_dump_json()) == state
    inputs = AratakiittoInputs(c6_preserve_stack=True, burst_prestack=True)
    assert AratakiittoInputs.model_validate_json(inputs.model_dump_json()) == inputs

    req = ActionRequest(
        party=[_itto(constellation=6)],
        character_states={CHARACTER_ID: AratakiittoState(stacks=2)},
        character_inputs={CHARACTER_ID: AratakiittoInputs(c6_preserve_stack=True)},
        action=cast_charged_attack(),
    )
    snapshot = req.model_dump(mode='json')
    res = calculate_action(req)
    assert req.model_dump(mode='json') == snapshot
    nxt = apply_action_result(req, res)
    assert CHARACTER_ID not in nxt.character_inputs

    # 开启与关闭日志数值一致，且 mechanism_id 全部来自 MECHANISMS
    declared = {m['id'] for m in MECHANISMS}
    battle_req = BattleRequest(
        party=[_itto(constellation=6), _geo_teammate('zhongli'), _geo_teammate('albedo')],
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            Swap(actor='zhongli'),
            Wait(frames=60),
        ])],
        damage_mode='expected', seed=7,
    )
    r_full = simulate_battle(battle_req.model_copy(update={'log_mode': 'full'}))
    r_none = simulate_battle(battle_req.model_copy(update={'log_mode': 'none'}))
    assert r_full.completed and r_none.completed
    assert r_full.total_damage == pytest.approx(r_none.total_damage, rel=1e-12)
    itto_mech_ids = {
        log.details['trace']['mechanism_id']
        for log in r_full.logs
        if log.kind == 'mechanism' and log.details['trace']['mechanism_id'].startswith('character:aratakiitto.')
    }
    assert itto_mech_ids and itto_mech_ids <= declared


# ---- 6. 按帧战斗：连击保留、攻速加速、C1/C2/C4/C6 时序、退场与确定性 -------------------

def test_battle_combo_preservation_and_saichi_validation():
    # N1 -> E -> N2 -> Dash -> N3 -> E(after Dash resets!) -> N1
    res = simulate_battle(BattleRequest(
        party=[_itto()],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),  # N1
            ActionCommand(action='skill'),   # keeps N1
            ActionCommand(action='normal'),  # N2
            ActionCommand(action='dash'),    # keeps N2
            ActionCommand(action='normal'),  # N3
            ActionCommand(action='dash'),    # keeps N3
            ActionCommand(action='normal'),  # N4
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert res.completed
    normals = [l.details['action'] for l in res.logs if l.kind == 'action_start' and l.details['action'].startswith('normal_attack_')]
    assert normals == ['normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4']

    # 连续两次左一文字斩应报错（同 gcsim）
    bad = simulate_battle(BattleRequest(
        party=[_itto()],
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
        ])],
        damage_mode='expected', seed=1,
    ))
    assert not bad.completed
    assert 'Saichi Slash' in (bad.error or '')


def test_battle_c1_c2_c4_timings_ushi_and_determinism():
    # C4 角色 + 双岩，验证：
    # - 一命第 75、135、165、195 帧叠层
    # - 二命第 9 帧回能 +12（双岩）且减 3 秒（180 帧）爆发冷却 -> 爆发冷却 900 帧而非 1080 帧
    # - 阿丑持续 360 帧后离场 +1 层
    # - 爆发 795 帧到期触发四命全队攻防 +20% 持续 10 秒并按时到期
    req = BattleRequest(
        party=[_itto(constellation=4), _geo_teammate('zhongli')],
        equipment_states={'aratakiitto': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill[travel=10,ushihit=2]'),
            Wait(frames=800),
            # 18 秒冷却减 3 秒 = 15 秒（900 帧），此时已到 933 帧可以放第二次爆发（先充能/或只检查冷却就绪帧）
            Wait(frames=650),
        ])],
        damage_mode='expected', log_mode='full', seed=42,
    )
    r1 = simulate_battle(req)
    r2 = simulate_battle(req)
    assert r1.completed and r2.completed
    assert r1.total_damage == r2.total_damage
    assert r1.final_state == r2.final_state

    # 二命第 9 帧：扣 70 能量后回 12 点能量，冷却就绪帧从 1080 缩短到 900
    c2_energy_logs = [l for l in r1.logs if l.kind == 'energy' and l.actor == CHARACTER_ID and l.frame == C2_DELAY_FRAMES]
    assert len(c2_energy_logs) == 1
    assert c2_energy_logs[0].details['after'] - c2_energy_logs[0].details['before'] == pytest.approx(12.0)
    c2_cd_logs = [l for l in r1.logs if l.kind == 'cooldown' and l.actor == CHARACTER_ID and l.details.get('reduced')]
    assert c2_cd_logs and c2_cd_logs[0].frame == C2_DELAY_FRAMES and c2_cd_logs[0].details['ready_frame'] == 900

    # 爆发在第 795 帧到期并触发四命，四命在第 795 + 600 = 1395 帧到期
    burst_exp = [l for l in r1.logs if l.kind == 'state_expire' and l.details.get('key') == 'aratakiitto.burst']
    assert len(burst_exp) == 1 and burst_exp[0].frame == BURST_DURATION_FRAMES
    c4_refresh = [l for l in r1.logs if l.kind == 'buff' and l.details.get('effect') == 'aratakiitto.c4' and l.details.get('operation') == 'refresh']
    c4_expire = [l for l in r1.logs if l.kind == 'buff' and l.details.get('effect') == 'aratakiitto.c4' and l.details.get('operation') == 'expire']
    assert len(c4_refresh) == 2 and all(l.frame == BURST_DURATION_FRAMES for l in c4_refresh)
    assert len(c4_expire) == 2 and all(l.frame == BURST_DURATION_FRAMES + 600 for l in c4_expire)

    # 阿丑于第 91 + 14 + 10 = 115 帧命中，于 115 + 360 = 475 帧离开
    ushi_exp = [l for l in r1.logs if l.kind == 'state_expire' and l.details.get('key') == 'aratakiitto.ushi']
    assert len(ushi_exp) == 1 and ushi_exp[0].frame == 91 + 14 + 10 + USHI_DURATION_FRAMES

    # 一命第 75、135、165、195 帧触发
    c1_frames = [
        l.frame for l in r1.logs
        if l.kind == 'mechanism' and l.details['trace']['mechanism_id'] == 'character:aratakiitto.c1'
    ]
    assert c1_frames == [C1_INITIAL_DELAY_FRAMES, *(C1_INITIAL_DELAY_FRAMES + o for o in C1_TICK_OFFSETS)]


def test_battle_plunge_collision_and_early_swap_c4():
    res = simulate_battle(BattleRequest(
        party=[_itto(constellation=4), _geo_teammate('zhongli')],
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='low_plunge[collision=1]'),
            ActionCommand(action='high_plunge[collision=1]'),
            Swap(actor='zhongli'),
            ActionCommand(action='normal'),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert res.completed
    plunge_hits = [l for l in res.logs if l.kind == 'damage' and l.actor == CHARACTER_ID]
    assert len(plunge_hits) == 4
    assert all(l.details['element'] == 'geo' for l in plunge_hits)
    # 退场即解除怒目鬼王并触发四命
    burst_exp = [l for l in res.logs if l.kind == 'state_expire' and l.details.get('key') == 'aratakiitto.burst']
    assert len(burst_exp) == 1 and burst_exp[0].details.get('reason') == 'switch'
    c4_refresh = [l for l in res.logs if l.kind == 'buff' and l.details.get('effect') == 'aratakiitto.c4' and l.details.get('operation') == 'refresh']
    assert len(c4_refresh) == 2


def test_battle_burst_attack_speed_only_during_normal_attack_state():
    # 爆发攻速：gcsim 只在普通攻击状态中生效。爆发后的首段普攻不加速（一段 → 二段 33 帧），
    # 在上一段动画内（含动画最后一帧）开始的下一段加速（二段 → 三段 36 → 33 帧），与 gcsim 三岩队对照一致。
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('aratakiitto'))], equipment_states={'aratakiitto': {'energy': 70}},
        log_mode='full', rotations=[Rotation(steps=[ActionCommand(action='burst')] + [ActionCommand(action='normal')] * 3
                                             + [Wait(frames=60)])]))
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'].startswith('normal_attack_')]
    assert [b - a for a, b in zip(starts, starts[1:])] == [33, 33]


def test_battle_attack_speed_reads_previous_action_state():
    # gcsim 在动作开始时按上一动作的状态读取攻速（与 gcsim 三岩队动作帧逐帧一致）：
    # 爆发攻速只在普通攻击状态中有值：战技后的一段不加速（一段 → 二段 33 帧），在上一段动画内（含动画最后一帧）
    # 开始的二段、三段加速（二段 → 三段 36 → 33），接在三段之后的第一刀逆袈裟也加速（47 → 43）；
    # 突破一只在重击状态中有值：逆袈裟之间按层数加速，终结一击之后的一段按 3 层加速（33 → 27）。
    steps = ['burst', 'skill', 'normal', 'normal', 'normal'] + ['charged_attack'] * 4 + ['normal', 'normal']
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('aratakiitto'))], equipment_states={'aratakiitto': {'energy': 70}},
        log_mode='full', rotations=[Rotation(steps=[ActionCommand(action=a) for a in steps] + [Wait(frames=60)])]))
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'action_start' and not e.details['background']]
    assert [b - a for a, b in zip(starts, starts[1:])] == [91, 42, 33, 33, 19, 43, 25, 26, 68, 27]


def test_geo_infusion_is_decided_at_hit_time():
    """gcsim itto.go Snapshot：动作开始时怒目鬼王仍在、命中前到期的一段普攻打出物理伤害。"""
    from types import SimpleNamespace
    from gi_simulator.models.actions import ActionRequest
    from gi_simulator.skills.aratakiitto.mechanics import before_hit, build_effects

    itto = _itto(constellation=0)
    req = ActionRequest(party=[itto], caster_index=0, active_index=0, action=cast_burst())
    req = apply_action_result(req, calculate_action(req))
    started = req.model_copy(update={'action': cast_normal_attack(1)})
    infused = build_effects(started).damages[0]
    assert infused.element == Element.GEO

    def resolve_at_hit(request):
        resolution = SimpleNamespace(skill=infused, additive_base_damage=0.0, modifier_usages=[])
        before_hit(request, resolution, None, None)
        return resolution.skill.element

    assert resolve_at_hit(started) == Element.GEO
    assert resolve_at_hit(end_burst(started)) == Element.NONE
