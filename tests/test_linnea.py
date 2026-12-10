"""character linnea: acceptance tests."""
import pytest
from enka.enums.gi import Element

from types import SimpleNamespace

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
    PartyMember,
    Reaction,
    ReactionContext,
    ReactionContributor,
    ReactionDamageRequest,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_reaction_damage,
    load_character,
    run_battle_config,
    simulate_battle,
)
from gi_simulator.catalog.characters import COLUMBINA, FURINA, LINNEA, ZIBAI
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.common import cast_kind
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.skills.linnea import actions as linnea
from gi_simulator.skills.linnea.mechanics import expire_linnea, reaction_state
from gi_simulator.skills.linnea.models import LinneaState

LID = LINNEA.character_id


def _action(key):
    from gi_simulator.skills.linnea.definition import DEFINITION
    return DEFINITION.action(key, 10)


def _artifacts():
    return artifacts_from_stats(
        main_stats=dict(sands='defense_percent', goblet='geo_damage_bonus', circlet='crit_damage'),
        substats={'defense_percent': 30, 'crit_rate': 30, 'crit_damage': 60},
    )


def _party(cons=0, allies=('furina',), active=0):
    members = [PartyMember(character=load_character('linnea'), artifacts=_artifacts(), constellation=cons)]
    for key in allies:
        members.append(PartyMember(character=load_character(key)))
    return members


def test_registration_and_upstream_data():
    registration = character_registration('linnea')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 60
    assert registration.skill_casts == ()


def test_basic_attacks_and_elements():
    party = _party()
    assert linnea.normal_attack_1().element == Element.NONE
    assert linnea.aimed_shot().element == Element.NONE
    assert linnea.charged_attack().element == Element.GEO
    n1 = calculate_action(ActionRequest(action=linnea.normal_attack_1(), party=party)).damages[0]
    aim = calculate_action(ActionRequest(action=linnea.aimed_shot(), party=party)).damages[0]
    charged = calculate_action(ActionRequest(action=linnea.charged_attack(), party=party)).damages[0]
    assert n1.expected > 0
    assert charged.expected > aim.expected


def test_skill_burst_and_a1_shred():
    party_non_gleam = _party(cons=0, allies=('furina',))
    req = ActionRequest(action=linnea.cast_skill(), party=party_non_gleam, character_states={LID: LinneaState()})
    res = calculate_action(req)
    req = apply_action_result(req, res)
    state = req.character_states[LID]
    assert state.lumi_active and state.lumi_form == 'super' and state.can_feed
    assert any(e.effect_id == 'linnea.a1_shred' and e.buff.elemental_resistance_shred[Element.GEO] == pytest.approx(0.15)
               for e in req.enemy_buffs)

    # 满辉：额外 -15% 岩抗（共 -30%）
    party_gleam = _party(cons=0, allies=('columbina', 'furina'))
    req_g = ActionRequest(action=linnea.cast_skill(), party=party_gleam, character_states={LID: LinneaState()})
    req_g = apply_action_result(req_g, calculate_action(req_g))
    assert any(e.effect_id == 'linnea.a1_shred' and e.buff.elemental_resistance_shred[Element.GEO] == pytest.approx(0.30)
               for e in req_g.enemy_buffs)

    # 爆发：全队首次治疗，且露米不在场时以超厉害形态召唤
    req_b = ActionRequest(action=linnea.cast_burst(), party=party_non_gleam, character_states={LID: LinneaState()},
                          health_states={LID: HealthState(current=5000, maximum=20000),
                                         FURINA.character_id: HealthState(current=5000, maximum=20000)})
    res_b = calculate_action(req_b)
    assert len(res_b.healings) == 2
    assert all(h.healing.amount > 0 for h in res_b.healings)
    req_b = apply_action_result(req_b, res_b)
    assert req_b.character_states[LID].lumi_active and req_b.character_states[LID].lumi_form == 'super'


def test_a4_em_sharing_follows_active_character_and_defense():
    party = _party(allies=('zibai', 'furina'))
    # 场上是芙宁娜（非月兆）-> 莉奈娅自己获得防御力 * 5% 精通
    req_furina = ActionRequest(action=linnea.cast_skill(), party=party, active_index=2,
                               character_states={LID: LinneaState()})
    linnea_stats_f = resolve_member_stats(req_furina, 0)
    furina_stats_f = resolve_member_stats(req_furina, 2)
    expected_em = linnea_stats_f['defense'] * 0.05
    assert furina_stats_f['elemental_mastery'] == pytest.approx(0)
    assert linnea_stats_f['elemental_mastery'] == pytest.approx(expected_em)

    # 场上切为兹白（月兆角色）-> 兹白获得莉奈娅防御力 * 5% 精通，莉奈娅自己不获得
    req_zibai = ActionRequest(action=linnea.cast_skill(), party=party, active_index=1,
                              character_states={LID: LinneaState()})
    linnea_stats_z = resolve_member_stats(req_zibai, 0)
    zibai_stats_z = resolve_member_stats(req_zibai, 1)
    assert linnea_stats_z['elemental_mastery'] == pytest.approx(0)
    assert zibai_stats_z['elemental_mastery'] == pytest.approx(expected_em + 60)  # 兹白突破四自带 +60 精通


def test_skill_feed_preconditions_and_cast_kind():
    party = _party()
    # cast_kind 对 skill_feed 返回 None（不是战技施放）
    feed_req = ActionRequest(action=linnea.cast_skill_feed(), party=party, character_states={LID: LinneaState()})
    assert cast_kind(feed_req) is None

    # 未施放 skill 时不能使用 skill_feed
    with pytest.raises(ValueError):
        calculate_action(feed_req)

    # skill 后可以使用 skill_feed，命中后转为普通厉害形态
    req = ActionRequest(action=linnea.cast_skill(), party=party, character_states={LID: LinneaState()})
    req = apply_action_result(req, calculate_action(req))
    req = req.model_copy(update={'action': linnea.cast_skill_feed()})
    res = calculate_action(req)
    assert len(res.damages) == 1
    assert res.damages[0].breakdown.reaction == Reaction.LUNAR_CRYSTALLIZE
    req = apply_action_result(req, res)
    assert req.character_states[LID].lumi_form == 'normal'
    assert not req.character_states[LID].can_feed

    # 普通厉害形态下不能再使用 skill_feed
    with pytest.raises(ValueError):
        calculate_action(req.model_copy(update={'action': linnea.cast_skill_feed()}))

    # 露米的后台攻击不是队伍动作：skill → 露米攻击 → skill_feed 仍然可以投喂
    req = ActionRequest(action=linnea.cast_skill(), party=party, character_states={LID: LinneaState()})
    req = apply_action_result(req, calculate_action(req))
    req = apply_action_result(req.model_copy(update={'action': _action('lumi_tick')}),
                              calculate_action(req.model_copy(update={'action': _action('lumi_tick')})))
    assert req.character_states[LID].can_feed
    assert len(calculate_action(req.model_copy(update={'action': linnea.cast_skill_feed()})).damages) == 1


def test_lumi_super_form_cycle_of_three():
    # 显式接口：超厉害形态三次一轮，有月笼时第三次是加力重锤；没有月笼时三次都是捶捶乱打
    def kinds(moondrift):
        party = _party(allies=('columbina', 'furina'))
        req = ActionRequest(action=linnea.cast_skill(), party=party, character_states={LID: LinneaState()})
        req = apply_action_result(req, calculate_action(req))
        req.character_states[LID].moondrift = moondrift
        out = []
        for _ in range(5):
            tick = req.model_copy(update={'action': _action('lumi_tick')})
            res = calculate_action(tick)
            out.append('heavy' if res.damages[0].breakdown.reaction == Reaction.LUNAR_CRYSTALLIZE else 'pummel')
            req = apply_action_result(tick, res)
        return out
    assert kinds(True) == ['pummel', 'pummel', 'heavy', 'pummel', 'pummel']
    assert kinds(False) == ['pummel'] * 5


def test_c1_c6_catalog_consumption_and_c2_c4_windows():
    # C1：战技获得 6 层；普通月结晶消耗 1 层（+75% 防御），百万吨重锤消耗至多 5 层（每层 +150% 防御）
    party_c1 = _party(cons=1, allies=('columbina', 'furina'))
    req = ActionRequest(action=linnea.cast_skill(), party=party_c1, character_states={LID: LinneaState()})
    req = apply_action_result(req, calculate_action(req))
    assert req.character_states[LID].catalog_stacks == 6

    # 百万吨重锤消耗 5 层，剩余 1 层
    res_feed = calculate_action(req.model_copy(update={'action': linnea.cast_skill_feed()}))
    req_after_feed = apply_action_result(req, res_feed)
    assert req_after_feed.character_states[LID].catalog_stacks == 1

    # 对比 0 命百万吨重锤伤害，1 命消耗 5 层显著更高
    party_c0 = _party(cons=0, allies=('columbina', 'furina'))
    req0 = ActionRequest(action=linnea.cast_skill(), party=party_c0, character_states={LID: LinneaState()})
    req0 = apply_action_result(req0, calculate_action(req0))
    res0_feed = calculate_action(req0.model_copy(update={'action': linnea.cast_skill_feed()}))
    assert res_feed.damages[0].expected > res0_feed.damages[0].expected * 1.3

    # C2 & C4：月笼谐奏事件触发窗口
    party_c4 = _party(cons=4, allies=('columbina', 'furina'))
    req_c4 = ActionRequest(action=linnea.cast_skill(), party=party_c4, active_index=0,
                           character_states={LID: LinneaState()})
    harmony_effects = ActionEffects()
    reaction_state(req_c4, SimpleNamespace(kind='moondrift_harmony'), harmony_effects)
    assert req_c4.character_states[LID].c2_active
    assert req_c4.character_states[LID].c4_active
    # 莉奈娅在场上时 C4 两份叠加（+50% 防御）；切换芙宁娜上场时莉奈娅 +25%、芙宁娜 +25%
    def_on_field = resolve_member_stats(req_c4, 0)['defense']
    req_c4_off = req_c4.model_copy(update={'active_index': 2})
    def_off_field = resolve_member_stats(req_c4_off, 0)['defense']
    assert def_on_field > def_off_field
    assert resolve_member_stats(req_c4_off, 2)['crit_damage'] == pytest.approx(0.5 + 0.4)

    # C6：直接叠满 18 层；消耗 2 倍层数且加成为 150%；满辉月结晶擢升 25%
    party_c6 = _party(cons=6, allies=('columbina', 'furina'))
    req_c6 = ActionRequest(action=linnea.cast_skill(), party=party_c6, character_states={LID: LinneaState()})
    req_c6 = apply_action_result(req_c6, calculate_action(req_c6))
    assert req_c6.character_states[LID].catalog_stacks == 18
    res_c6_feed = calculate_action(req_c6.model_copy(update={'action': linnea.cast_skill_feed()}))
    req_c6_after = apply_action_result(req_c6, res_c6_feed)
    assert req_c6_after.character_states[LID].catalog_stacks == 8  # 18 - 10
    assert res_c6_feed.damages[0].expected > res_feed.damages[0].expected * 1.5

    # C6 层数不足 2 层（仅剩 1 层）时不消耗、不触发加成
    req_c6_1 = req_c6.model_copy(update={'character_states': {LID: LinneaState(catalog_stacks=1, lumi_active=True, can_feed=True)}})
    res_c6_1 = calculate_action(req_c6_1.model_copy(update={'action': linnea.cast_skill_feed()}))
    req_c6_1_after = apply_action_result(req_c6_1, res_c6_1)
    assert req_c6_1_after.character_states[LID].catalog_stacks == 1

    # 独立月结晶伤害同样受六命擢升与一命消耗
    contrib = ReactionContributor(source_id=ZIBAI.character_id, crit_rate=0.5, crit_damage=1.0)
    rd = calculate_reaction_damage(ReactionDamageRequest(
        reaction=Reaction.LUNAR_CRYSTALLIZE, element=Element.GEO, contributors=[contrib],
    ))
    assert rd.expected > 0

    # 到期函数清理状态
    expired = expire_linnea(req_c4, 'c4')
    assert not expired.character_states[LID].c4_active


def _lumi_hits(result):
    return [(e.frame, 'heavy' if '加力重锤' in e.details['skill'] else 'pummel') for e in result.logs
            if e.kind == 'damage' and ('加力重锤' in e.details.get('skill', '') or '捶捶乱打' in e.details.get('skill', ''))]


def test_battle_lumi_alternation_feed_and_c2_harmony():
    # 1. 无月笼（仅莉奈娅）：超厉害形态只打出捶捶乱打（每次 2 段相隔 21 帧），108 帧首次、之后每 141 帧
    no_drift = simulate_battle(BattleRequest(
        party=_party(cons=0, allies=('furina',)),
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=600),
        ])],
    ))
    assert no_drift.completed
    assert _lumi_hits(no_drift) == [(f + d, 'pummel') for f in (108, 249, 390, 531) for d in (0, 21)]

    # 2. 有月笼 + 二命 + 满辉：加力重锤与捶捶乱打交替出现，且加力重锤触发月笼谐奏
    with_drift = simulate_battle(BattleRequest(
        party=_party(cons=2, allies=('columbina', 'furina')),
        damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='furina'), ActionCommand(action='skill'),
            Swap(actor='linnea'), ActionCommand(action='charged_attack'),
            Wait(frames=60),
            ActionCommand(action='charged_attack'),
            Wait(frames=60),
            ActionCommand(action='charged_attack'),  # 第 3 次水结晶形成月笼
            Wait(frames=60),
            ActionCommand(action='skill'),
            Wait(frames=700),
        ])],
    ))
    assert with_drift.completed
    # 三次一轮：捶捶乱打、141 帧后捶捶乱打、109 帧后加力重锤、61 帧后下一轮
    cast = next(e.frame for e in with_drift.logs
                if e.kind == 'action_start' and e.actor == LID and e.details.get('action') == 'skill')
    expected = [(108, 'pummel'), (129, 'pummel'), (249, 'pummel'), (270, 'pummel'), (358, 'heavy'),
                (419, 'pummel'), (440, 'pummel'), (560, 'pummel'), (581, 'pummel'), (669, 'heavy'), (730, 'pummel')]
    assert _lumi_hits(with_drift)[:len(expected)] == [(cast + f, kind) for f, kind in expected]
    assert with_drift.final_state['characters'][str(LID)]['c2_active']
    assert any(e.kind == 'damage' and e.details.get('skill') == 'lunar_crystallize' for e in with_drift.logs)

    # 3. 连续点按投喂后转为普通厉害形态（百万吨重锤命中后 132 帧首次、321 帧间隔），再放爆发重置持续时间不改回超厉害形态
    feed_battle = simulate_battle(BattleRequest(
        party=_party(cons=2, allies=('columbina', 'furina')),
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='skill_feed'),
            Wait(frames=150),
            ActionCommand(action='burst'),
            Wait(frames=400),
        ])],
    ))
    assert feed_battle.completed
    assert feed_battle.final_state['characters'][str(LID)]['lumi_form'] == 'normal'
    megaton_logs = [e for e in feed_battle.logs if e.kind == 'damage' and '百万吨重锤' in e.details.get('skill', '')]
    assert len(megaton_logs) == 1
    megaton = megaton_logs[0].frame
    # 连续点按期间露米停止攻击：百万吨重锤之前没有任何露米攻击
    assert [hit for hit in _lumi_hits(feed_battle) if hit[0] < megaton] == []
    assert _lumi_hits(feed_battle)[:4] == [(megaton + f, 'pummel') for f in (132, 153, 453, 474)]

    # 4. skill 之后接其他动作再 skill_feed 报错
    bad_feed = simulate_battle(BattleRequest(
        party=_party(cons=0, allies=('furina',)),
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='skill_feed'),
        ])],
    ))
    assert not bad_feed.completed
    assert 'skill_feed' in (bad_feed.error or '')

    # 5. 简化 JSON 配置可跑通，包含加力重锤、skill_feed 转普通厉害形态与满辉二命谐奏
    cfg_result = run_battle_config('configs/battle/linnea.run.json')
    assert cfg_result.completed
    assert any(e.kind == 'damage' and '加力重锤' in e.details.get('skill', '') for e in cfg_result.logs)
    assert any(e.kind == 'state' and e.details.get('key') == 'linnea.c2' for e in cfg_result.logs)
    assert any(e.kind == 'damage' and e.details.get('skill') == 'lunar_crystallize' for e in cfg_result.logs)
    assert cfg_result.final_state['characters'][str(LID)]['lumi_form'] == 'normal'


def _run(steps, cons=2, allies=('columbina', 'furina')):
    return simulate_battle(BattleRequest(party=_party(cons=cons, allies=allies), damage_mode='expected',
                                         log_mode='full', rotations=[Rotation(steps=steps)]))


def _frame_of(result, action):
    return next(e.frame for e in result.logs if e.kind == 'action_start' and e.details.get('action') == action)


def test_battle_feed_window_pause_and_snapshot():
    # 1. 投喂须在战技动作结束后 30 帧内（含）开始
    ok = _run([ActionCommand(action='skill'), Wait(frames=30), ActionCommand(action='skill_feed'), Wait(frames=120)],
              cons=0, allies=('furina',))
    assert ok.completed
    late = _run([ActionCommand(action='skill'), Wait(frames=31), ActionCommand(action='skill_feed')],
                cons=0, allies=('furina',))
    assert not late.completed and 'skill_feed' in (late.error or '')

    # 2. 连按 60 帧不计入露米持续时间：结束时刻顺延 60 帧，突破一减抗同步顺延；点按完成时锁定面板，第 100 帧命中
    fed = _run([ActionCommand(action='skill'), ActionCommand(action='skill_feed'), Wait(frames=200)])
    cast, feed = _frame_of(fed, 'skill'), _frame_of(fed, 'skill_feed')
    summons = [e.details['end_frame'] for e in fed.logs if e.kind == 'summon' and e.details.get('effect') == 'linnea.lumi']
    assert summons == [cast + 1500, cast + 1560]
    shred = [e.details['duration'] for e in fed.logs
             if e.kind == 'buff' and e.details.get('effect') == 'linnea.a1_shred' and e.details.get('operation') == 'refresh']
    assert shred[-1] == pytest.approx((cast + 1560 - feed) / 60)
    assert any(e.kind == 'stat_snapshot' and e.frame == feed + 60 and e.details.get('action') == 'skill_feed'
               for e in fed.logs)
    megaton = next(e for e in fed.logs if e.kind == 'damage' and '百万吨重锤' in e.details.get('skill', ''))
    assert megaton.frame == feed + 100

    # 3. 点按完成后切到月兆角色：百万吨重锤沿用锁定时莉奈娅在前台的突破四精通，之后普通厉害形态按实时增益结算
    swapped = _run([ActionCommand(action='skill'), ActionCommand(action='skill_feed'), Swap(actor='columbina'),
                    Wait(frames=200)])
    hits = [e for e in swapped.logs if e.kind == 'damage' and '露米' in e.details.get('skill', '')]
    a4 = lambda e: [u['timing'] for u in e.details['buff_usages'] if u['name'] == '万类博物图鉴']
    assert '百万吨重锤' in hits[0].details['skill'] and a4(hits[0]) == ['snapshot']
    assert hits[0].details['expected'] == pytest.approx(megaton.details['expected'])
    assert '捶捶乱打' in hits[1].details['skill'] and a4(hits[1]) == []

    # 4. 投喂中放元素爆发：从爆发起算持续时间，不再额外顺延，形态仍转为普通厉害形态
    bursted = _run([ActionCommand(action='skill'), ActionCommand(action='skill_feed'), ActionCommand(action='burst'),
                    Wait(frames=200)])
    assert bursted.completed
    burst = _frame_of(bursted, 'burst')
    ends = [e.details['end_frame'] for e in bursted.logs if e.kind == 'summon' and e.details.get('effect') == 'linnea.lumi']
    assert ends[-1] == burst + 1500
    assert bursted.final_state['characters'][str(LID)]['lumi_form'] == 'normal'


def test_battle_direct_lunar_hits_do_not_apply_geo():
    # 月笼存在时的加力重锤与百万吨重锤为 0U：命中时不附着、不触发反应；捶捶乱打仍附着岩元素
    steps = [Swap(actor='furina'), ActionCommand(action='skill'), Swap(actor='linnea'),
             ActionCommand(action='charged_attack'), Wait(frames=60), ActionCommand(action='charged_attack'),
             Wait(frames=60), ActionCommand(action='charged_attack'), Wait(frames=60),
             ActionCommand(action='skill'), Wait(frames=700)]
    result = _run(steps)
    heavy = {e.frame for e in result.logs if e.kind == 'damage' and '加力重锤' in e.details.get('skill', '')}
    pummel = {e.frame for e in result.logs if e.kind == 'damage' and '捶捶乱打' in e.details.get('skill', '')}
    assert heavy and pummel
    geo = lambda frames: [e for e in result.logs if e.kind == 'aura' and e.actor == LID
                          and e.details.get('element') == 'geo' and e.frame in frames]
    assert geo(heavy) == []
    assert geo(pummel)

    fed = _run([ActionCommand(action='skill'), ActionCommand(action='skill_feed'), Wait(frames=200)])
    megaton = {e.frame for e in fed.logs if e.kind == 'damage' and '百万吨重锤' in e.details.get('skill', '')}
    assert megaton and [e for e in fed.logs if e.kind == 'aura' and e.frame in megaton] == []


def test_expire_lumi_removes_a1_shred():
    party = _party(cons=0, allies=('furina',))
    req = ActionRequest(action=linnea.cast_skill(), party=party, character_states={LID: LinneaState()})
    req = apply_action_result(req, calculate_action(req))
    assert any(getattr(b, 'effect_id', None) == 'linnea.a1_shred' for b in req.enemy_buffs)
    req = expire_linnea(req, 'lumi')
    assert not req.character_states[LID].lumi_active
    assert not any(getattr(b, 'effect_id', None) == 'linnea.a1_shred' for b in req.enemy_buffs)
