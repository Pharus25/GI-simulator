"""提纳里：上游校验、显式动作规则、命座与按帧战斗机制验收测试。"""
import json
import pathlib

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    PartyMember,
    ReactionEvent,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.tighnari import (
    CHARACTER_ID,
    DEFINITION,
    TighnariState,
    aimed_shot,
    c6_clusterbloom_arrow,
    cast_aimed_shot,
    cast_burst,
    cast_charged_attack,
    cast_charged_attack_1,
    cast_high_plunge,
    cast_low_plunge,
    cast_normal_attack,
    cast_plunge_collision,
    cast_skill,
    charged_attack_1,
    clusterbloom_arrow,
    expire,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    plunge_collision,
    secondary_tanglevine_shaft,
    skill,
    tanglevine_shaft,
    wreath_arrow,
)
from gi_simulator.skills.tighnari.definition import (
    A1_MASTERY,
    A4_BONUS_MAX,
    A4_BONUS_PER_MASTERY,
    C1_CRIT_RATE,
    C2_DENDRO_BONUS,
    C4_MASTERY_BASE,
    C4_MASTERY_ENHANCED,
)

ID = CHARACTER_ID
FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'tighnari'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text(encoding='utf-8'))['tighnari']


def param(combat: str, name: str, level: int = 10) -> float:
    return TALENTS[combat][name][level - 1]


def make_request(action, *, cons=0, ascension=6, level=90, state=None, buffs=(), events=(),
                 stat_snapshot=None, active=0):
    member = PartyMember(
        character=load_character('tighnari', level=level, ascension=ascension),
        constellation=cons,
        buffs=list(buffs),
    )
    teammate = PartyMember(character=load_character('yaemiko', level=90, ascension=6))
    return ActionRequest(
        action=action,
        party=[member, teammate],
        caster_index=0,
        active_index=active,
        character_states={ID: state} if state is not None else {},
        combat_events=list(events),
        stat_snapshot=stat_snapshot,
    )


def step(req: ActionRequest, action, *, events=()):
    nxt = req.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'combat_events': list(events)})
    res = calculate_action(nxt)
    return apply_action_result(nxt, res), res


def test_registration_and_upstream_validation(tmp_path):
    reg = character_registration('tighnari')
    assert reg.character_id == ID
    assert reg.energy_max == 40
    assert reg.constellation_id == 6901
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)

    broken = tmp_path / 'broken'
    for rel in ('ChineseSimplified/talents/tighnari.json',
                'ChineseSimplified/constellations/tighnari.json', 'stats/talents.json'):
        (broken / rel).parent.mkdir(parents=True, exist_ok=True)
        (broken / rel).write_text((FIXTURES / rel).read_text(encoding='utf-8'), encoding='utf-8')
    path = broken / 'ChineseSimplified/constellations/tighnari.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    data['c4']['description'] = '修改后的描述'
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(ValueError, match='c4 description changed'):
        validate(broken)


def test_components_and_talent_levels():
    assert normal_attack_1(level=10).multiplier == pytest.approx(param('combat1', 'param1'))
    assert normal_attack_2(level=10).multiplier == pytest.approx(param('combat1', 'param2'))
    assert normal_attack_3_hit_1(level=10).multiplier == pytest.approx(param('combat1', 'param3'))
    assert normal_attack_3_hit_2(level=10).multiplier == pytest.approx(param('combat1', 'param3'))
    assert normal_attack_4(level=10).multiplier == pytest.approx(param('combat1', 'param4'))
    assert aimed_shot(level=10).element == Element.NONE
    assert aimed_shot(level=10).damage_type == 'charged'
    assert charged_attack_1(level=10).element == Element.DENDRO
    assert charged_attack_1(level=10).damage_type == 'charged'
    assert wreath_arrow(level=10).multiplier == pytest.approx(param('combat1', 'param7'))
    assert clusterbloom_arrow(level=10).multiplier == pytest.approx(param('combat1', 'param8'))
    assert c6_clusterbloom_arrow().multiplier == pytest.approx(1.5)
    assert c6_clusterbloom_arrow().element == Element.DENDRO
    assert c6_clusterbloom_arrow().damage_type == 'charged'
    assert {plunge_collision().damage_type, low_plunge().damage_type, high_plunge().damage_type} == {'plunge'}
    assert skill(level=10).multiplier == pytest.approx(param('combat2', 'param1'))
    assert skill(level=10).element == Element.DENDRO
    assert tanglevine_shaft(level=10).multiplier == pytest.approx(param('combat3', 'param1'))
    assert secondary_tanglevine_shaft(level=10).multiplier == pytest.approx(param('combat3', 'param2'))

    # 三命加爆发，五命加战技，封顶 15，final 不重复加级。
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat3', 13, 3, 'base') == 15
    assert DEFINITION.talent_level('combat3', 10, 3, 'final') == 10
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 10

    with pytest.raises(ValueError, match='1..4'):
        cast_normal_attack(5)
    with pytest.raises(ValueError, match='Unknown Tighnari action'):
        calculate_action(make_request(DEFINITION.action('nonexistent')))
    with pytest.raises(ValueError, match='hold param'):
        calculate_action(make_request(cast_charged_attack(hold=3)))
    with pytest.raises(ValueError, match='does not accept parameters'):
        act = cast_skill()
        act.params['bad'] = 1
        calculate_action(make_request(act))


def test_normal_aimed_plunge_and_suffusion_flow():
    # N3 为两段物理伤害；aimed_shot / charged_attack_1 / plunges 均正常结算。
    res_n3 = calculate_action(make_request(cast_normal_attack(3)))
    assert len(res_n3.damages) == 2
    assert all(d.breakdown.skill_multiplier == pytest.approx(param('combat1', 'param3')) for d in res_n3.damages)
    assert all(d.breakdown.damage_bonus_multiplier == pytest.approx(1.0) for d in res_n3.damages)
    res_aim0 = calculate_action(make_request(cast_aimed_shot()))
    assert res_aim0.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', 'param5'))
    res_aim1 = calculate_action(make_request(cast_charged_attack_1()))
    assert res_aim1.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', 'param6'))
    assert res_aim1.damages[0].breakdown.damage_bonus_multiplier > 1.0  # 突破自带草元素伤害加成
    for action, p_key in (
        (cast_plunge_collision(), 'param9'),
        (cast_low_plunge(), 'param10'),
        (cast_high_plunge(), 'param11'),
    ):
        res_p = calculate_action(make_request(action))
        assert res_p.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', p_key))

    # 施放战技获得 3 箭通塞识；连续 3 次花筥箭逐次消耗，期间 hold=0/1 仍强制花筥箭。
    req, res_e = step(make_request(cast_skill()), cast_skill())
    assert len(res_e.damages) == 1
    assert req.character_states[ID].wreath_arrows == 3
    assert req.character_states[ID].vijnanasuffusion is True

    req, res_ca1 = step(req, cast_charged_attack(hold=0))
    assert len(res_ca1.damages) == 5  # 1 花筥箭 + 4 藏蕴花矢
    assert req.character_states[ID].wreath_arrows == 2
    assert req.character_states[ID].a1 is True
    assert resolve_member_stats(req, 0)['elemental_mastery'] == pytest.approx(A1_MASTERY)

    req, _ = step(req, cast_charged_attack(hold=1))
    assert req.character_states[ID].wreath_arrows == 1
    req, _ = step(req, cast_charged_attack())
    assert req.character_states[ID].wreath_arrows == 0
    assert req.character_states[ID].vijnanasuffusion is False

    # 通塞识结束后，hold=0 发射物理瞄准、hold=1 发射一段蓄力草箭。
    _, res_h0 = step(req, cast_charged_attack(hold=0))
    assert len(res_h0.damages) == 1
    assert res_h0.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', 'param5'))
    _, res_h1 = step(req, cast_charged_attack(hold=1))
    assert len(res_h1.damages) == 1
    assert res_h1.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat1', 'param6'))

    # 突破一在未达突破 1 时不生效；到期函数不修改原请求。
    req_a0, _ = step(make_request(cast_charged_attack(), level=20, ascension=0), cast_charged_attack())
    assert req_a0.character_states[ID].a1 is False
    expired = expire(req, 'a1')
    assert req.character_states[ID].a1 is True
    assert expired.character_states[ID].a1 is False


def test_a4_em_scaling_cap_and_live_snapshot():
    # 突破四：仅对重击与爆发生效，每点精通 +0.06%，封顶 60%（1000 精通）。
    # 同 60 级下比较突破 3（未解锁突破四）与突破 4（已解锁突破四），突破属性增量与突破四可分开核对。
    em_400 = Buff(name='精通测试', elemental_mastery=400)
    em_1500 = Buff(name='溢出精通', elemental_mastery=1500)
    no_em_a4 = calculate_action(make_request(cast_charged_attack_1(), level=70, ascension=4)).damages[0]
    a4_ca = calculate_action(make_request(cast_charged_attack_1(), level=70, ascension=4, buffs=[em_400])).damages[0]
    a4_cap = calculate_action(make_request(cast_charged_attack_1(), level=70, ascension=4, buffs=[em_1500])).damages[0]
    assert a4_ca.breakdown.damage_bonus_multiplier - no_em_a4.breakdown.damage_bonus_multiplier == pytest.approx(
        400 * A4_BONUS_PER_MASTERY / 100
    )
    assert a4_cap.breakdown.damage_bonus_multiplier - no_em_a4.breakdown.damage_bonus_multiplier == pytest.approx(
        A4_BONUS_MAX / 100
    )

    # 突破 3 不触发突破四。
    a3_no_em = calculate_action(make_request(cast_charged_attack_1(), level=60, ascension=3)).damages[0]
    a3_em = calculate_action(make_request(cast_charged_attack_1(), level=60, ascension=3, buffs=[em_400])).damages[0]
    assert a3_em.breakdown.damage_bonus_multiplier == pytest.approx(a3_no_em.breakdown.damage_bonus_multiplier)

    # 爆发享受突破四，战技与普攻不享受。
    no_em_q = calculate_action(make_request(cast_burst(), level=90, ascension=6)).damages[0]
    a4_q = calculate_action(make_request(cast_burst(), level=90, ascension=6, buffs=[em_400])).damages[0]
    assert a4_q.breakdown.damage_bonus_multiplier - no_em_q.breakdown.damage_bonus_multiplier == pytest.approx(
        400 * A4_BONUS_PER_MASTERY / 100
    )
    no_em_e = calculate_action(make_request(cast_skill(), level=90, ascension=6)).damages[0]
    a4_e = calculate_action(make_request(cast_skill(), level=90, ascension=6, buffs=[em_400])).damages[0]
    assert a4_e.breakdown.damage_bonus_multiplier == pytest.approx(no_em_e.breakdown.damage_bonus_multiplier)

    # 锁面板时突破四仍按命中时的实时精通读取（与 gcsim AttackMod 一致）。
    req_snap = make_request(cast_charged_attack_1(), level=70, ascension=4)
    snap = capture_stat_snapshot(req_snap, 0)  # 冻结时精通为 0
    req_live_em = make_request(cast_charged_attack_1(), level=70, ascension=4, buffs=[em_400], stat_snapshot=snap)
    res_live = calculate_action(req_live_em).damages[0]
    assert res_live.breakdown.damage_bonus_multiplier - no_em_a4.breakdown.damage_bonus_multiplier == pytest.approx(
        400 * A4_BONUS_PER_MASTERY / 100
    )


def test_constellations_c1_c2_c4_c6():
    # 一命：重击暴击率 +15%，普攻/战技/爆发不受影响。
    c0_ca = calculate_action(make_request(cast_charged_attack_1(), cons=0)).damages[0]
    c1_ca = calculate_action(make_request(cast_charged_attack_1(), cons=1)).damages[0]
    assert c1_ca.effective_crit_rate - c0_ca.effective_crit_rate == pytest.approx(C1_CRIT_RATE / 100)
    c0_e = calculate_action(make_request(cast_skill(), cons=0)).damages[0]
    c1_e = calculate_action(make_request(cast_skill(), cons=1)).damages[0]
    assert c1_e.effective_crit_rate == pytest.approx(c0_e.effective_crit_rate)

    # 二命：首次施放战技时，自身初段不吃新开启的 +20% 草伤；之后开启二命，后续动作吃到 +20% 草伤。
    req0 = make_request(cast_skill(), cons=2)
    res_e1 = calculate_action(req0)
    assert res_e1.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(c0_e.breakdown.damage_bonus_multiplier)
    req1 = apply_action_result(req0, res_e1)
    assert req1.character_states[ID].c2 is True
    res_e2 = calculate_action(req1.model_copy(update={'action': cast_skill()}))
    assert (res_e2.damages[0].breakdown.damage_bonus_multiplier - c0_e.breakdown.damage_bonus_multiplier
            == pytest.approx(C2_DENDRO_BONUS / 100))
    assert expire(req1, 'c2').character_states[ID].c2 is False

    # 四命：施放爆发立即全队 +60 精通（含本次爆发自身），爆发触发草系反应提升至 +120；非爆发/持续燃烧/无关反应不升级。
    req_q = make_request(cast_burst(), cons=4, level=60, ascension=3)
    res_q = calculate_action(req_q)
    assert len(res_q.damages) == 12
    req_after_q = apply_action_result(req_q, res_q)
    assert resolve_member_stats(req_after_q, 0)['elemental_mastery'] == pytest.approx(C4_MASTERY_BASE)
    assert resolve_member_stats(req_after_q, 1)['elemental_mastery'] == pytest.approx(C4_MASTERY_BASE)

    # 非爆发触发蔓延不升级；持续燃烧（ongoing=True）不升级。
    req_no_up, _ = step(req_after_q, cast_normal_attack(1), events=[
        ReactionEvent(source_id=ID, reaction=Reaction.SPREAD, elements=[Element.DENDRO, Element.ELECTRO],
                      damage_type='charged'),
        ReactionEvent(source_id=ID, reaction=Reaction.BURNING, elements=[Element.DENDRO, Element.PYRO],
                      damage_type='burst', ongoing=True),
    ])
    assert resolve_member_stats(req_no_up, 0)['elemental_mastery'] == pytest.approx(C4_MASTERY_BASE)

    # 爆发触发 5 种指定反应之一（蔓延/原激化/绽放/月绽放/初次燃烧）均升级为 +120。
    for reaction, elements in (
        (Reaction.SPREAD, [Element.DENDRO, Element.ELECTRO]),
        (Reaction.QUICKEN, [Element.DENDRO, Element.ELECTRO]),
        (Reaction.BLOOM, [Element.DENDRO, Element.HYDRO]),
        (Reaction.LUNAR_BLOOM, [Element.DENDRO, Element.HYDRO]),
        (Reaction.BURNING, [Element.DENDRO, Element.PYRO]),
    ):
        req_up, _ = step(req_after_q, cast_normal_attack(1), events=[
            ReactionEvent(source_id=ID, reaction=reaction, elements=elements, damage_type='burst'),
        ])
        assert resolve_member_stats(req_up, 0)['elemental_mastery'] == pytest.approx(C4_MASTERY_ENHANCED)
        assert resolve_member_stats(req_up, 1)['elemental_mastery'] == pytest.approx(C4_MASTERY_ENHANCED)

    # 六命：花筥箭额外产生 1 枚 150% 攻击力藏蕴花矢（共 6 段）。
    res_c6 = calculate_action(make_request(cast_charged_attack(), cons=6))
    assert len(res_c6.damages) == 6
    assert res_c6.damages[-1].breakdown.skill_multiplier == pytest.approx(1.5)


def test_state_validation_and_json_roundtrip():
    state = TighnariState(wreath_arrows=2, a1=True, c2=True)
    restored = TighnariState.model_validate_json(state.model_dump_json())
    assert restored == state and restored.vijnanasuffusion is True

    with pytest.raises(ValueError, match='ascension 1'):
        calculate_action(make_request(cast_normal_attack(1), level=20, ascension=0, state=TighnariState(a1=True)))
    with pytest.raises(ValueError, match='constellation 2'):
        calculate_action(make_request(cast_normal_attack(1), cons=1, state=TighnariState(c2=True)))
    with pytest.raises(ValueError, match='Unknown Tighnari expiry window'):
        expire(make_request(cast_normal_attack(1)), 'unknown')


def test_timed_battle_mechanics_and_determinism():
    def run(cons: int, *, log_mode: str = 'full', seed: int = 7):
        return simulate_battle(BattleRequest(
            party=[
                PartyMember(character=load_character('zhongli'), constellation=0),
                PartyMember(character=load_character('yaemiko'), constellation=0),
                PartyMember(character=load_character('tighnari'), constellation=cons),
            ],
            equipment_states={'zhongli': {'energy': 40}, 'yaemiko': {'energy': 90}, 'tighnari': {'energy': 40}},
            rotations=[Rotation(steps=[
                Swap(actor='zhongli'),
                ActionCommand(action='skill_hold[nostele=1]'),
                Swap(actor='yaemiko'),
                ActionCommand(action='skill'),
                ActionCommand(action='skill'),
                ActionCommand(action='skill'),
                Swap(actor='tighnari'),
                ActionCommand(action='skill'),
                ActionCommand(action='charged_attack'),
                ActionCommand(action='burst'),
                ActionCommand(action='charged_attack'),
                ActionCommand(action='charged_attack'),
                Wait(frames=120),
            ])],
            damage_mode='expected',
            log_mode=log_mode,
            seed=seed,
        ))

    r_c0_a = run(0, log_mode='full', seed=7)
    r_c0_b = run(0, log_mode='none', seed=7)
    assert r_c0_a.completed and r_c0_b.completed
    # 同种子确定性且日志开关不影响数值。
    assert r_c0_a.total_damage == pytest.approx(r_c0_b.total_damage)
    assert r_c0_a.duration_frames == r_c0_b.duration_frames

    # 战技产 3 或 4 颗草微粒。
    particles = [e.details['count'] for e in r_c0_a.logs
                 if e.kind == 'particles_spawn' and e.actor == ID and e.details.get('element') == 'dendro']
    assert len(particles) == 1 and particles[0] in (3, 4)

    # 爆发 12 段共用 3 次 / 2.5 秒附着冷却 -> 4 次蔓激化。
    burst_hits = [e for e in r_c0_a.logs
                  if e.kind == 'damage' and e.actor == ID and '缠藤箭' in e.details.get('skill', '')]
    assert len(burst_hits) == 12
    assert sum(1 for e in burst_hits if e.details.get('reaction') == 'spread') == 4

    # C6 缩短 3 箭蓄力时间（每箭减 33 帧，共 99 帧）并多 3 枚独立附着额外藏蕴花矢。
    r_c6 = run(6, log_mode='full', seed=7)
    assert r_c6.completed
    assert r_c0_a.duration_frames - r_c6.duration_frames == 99
    c6_extra = [e for e in r_c6.logs
                if e.kind == 'damage' and e.actor == ID and '由硕实品论应果' in e.details.get('skill', '')]
    assert len(c6_extra) == 3
    assert all(e.details.get('reaction') == 'spread' for e in c6_extra)

    # C4 在按帧战斗中随爆发首次蔓延自动升级至 120 精通（可通过机制日志观测到触发记录）。
    c4_traces = [e.details['trace'] for e in r_c6.logs
                 if e.kind == 'mechanism' and e.details.get('trace', {}).get('mechanism_id') == 'character:tighnari.c4']
    assert any(t.get('details', {}).get('mastery') == C4_MASTERY_BASE for t in c4_traces)
    assert any(t.get('details', {}).get('mastery') == C4_MASTERY_ENHANCED for t in c4_traces)


def test_battle_params_c2_expiry_and_adapter_isolation():
    # 验证 travel / wreath / hold 参数平移命中帧、C2 在 810 帧到期、两次独立战斗适配器互不干扰。
    def run_single(actions, *, cons=2):
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('tighnari'), constellation=cons)],
            equipment_states={'tighnari': {'energy': 40}},
            rotations=[Rotation(steps=[*[ActionCommand(action=a) for a in actions], Wait(frames=60)])],
            damage_mode='expected', log_mode='full', seed=1,
        ))

    r_default = run_single(['skill', 'charged_attack'])
    r_shifted = run_single(['skill[travel=8]', 'charged_attack[travel=15,wreath=25]'])
    assert r_default.completed and r_shifted.completed
    # skill 命中从第 20 帧变为第 23 帧；charged_attack 在第 20 帧起手，放箭 33 帧（第 53 帧）：
    # 默认花筥箭 63 / 花矢 98，调整后花筥箭 68 / 花矢 93。
    def hits_of(res):
        return [(e.frame, e.details['skill']) for e in res.logs if e.kind == 'damage']
    d_hits = hits_of(r_default)
    s_hits = hits_of(r_shifted)
    assert d_hits[0][0] == 20 and s_hits[0][0] == 23
    assert d_hits[1][0] == 63 and s_hits[1][0] == 68
    assert d_hits[2][0] == 98 and s_hits[2][0] == 93

    # 二命领域加成在第 20 帧生效、第 830 帧（+810 帧）到期；等待 900 帧后再次施放一段蓄力不吃二命。
    r_exp = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('tighnari'), constellation=2)],
        equipment_states={'tighnari': {'energy': 40}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack_1'),
            Wait(frames=900),
            ActionCommand(action='charged_attack_1'),
            Wait(frames=20),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert r_exp.completed
    ca1_dmgs = [e.details['amount'] for e in r_exp.logs if e.kind == 'damage' and '一段蓄力' in e.details['skill']]
    assert len(ca1_dmgs) == 2 and ca1_dmgs[0] > ca1_dmgs[1]

    # 两次独立战斗互不串状态。
    r_again = run_single(['skill', 'charged_attack'])
    assert r_again.total_damage == pytest.approx(r_default.total_damage)

