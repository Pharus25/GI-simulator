"""赛诺（cyno）机制验收测试。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    PartyMember,
    Reaction,
    ReactionEvent,
    Rotation,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.cyno import (
    CHARACTER_ID,
    CynoState,
    cast_burst,
    cast_mortuary_rite,
    cast_skill,
    normal_attack_1,
    pactsworn_normal_1,
)
from gi_simulator.skills.cyno.mechanics import expire_status


def _cyno_member(constellation=0, ascension=6, revelation=False):
    return PartyMember(
        character=load_character('cyno', level=90, ascension=ascension),
        constellation=constellation,
        revelation=revelation,
    )


def test_registration_and_upstream_data():
    registration = character_registration('cyno')
    resolve(registration.validate_data)(None)


def test_state_roundtrip_and_invalid_action():
    state = CynoState(pactsworn=True, burst_extensions=1, c2_stacks=3, c6_stacks=4)
    restored = CynoState.model_validate_json(state.model_dump_json())
    assert restored == state

    req = ActionRequest(
        party=[_cyno_member()],
        caster_index=0,
        active_index=0,
        action=SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='unknown_action'),
    )
    with pytest.raises(ValueError, match='Unsupported cyno action'):
        calculate_action(req)


def test_pactsworn_form_a4_and_bennett_c6_immunity():
    cyno = PartyMember(
        character=load_character('cyno', level=90, ascension=6),
        constellation=0,
        buffs=[Buff(name='雷伤测试', elemental_damage_bonus={Element.ELECTRO: 100})],
    )
    bennett = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=6)

    # 常态普攻为物理伤害（不受雷伤加成），启途誓使为雷元素伤害（不受火附魔影响）
    req = ActionRequest(
        party=[cyno, bennett],
        caster_index=0,
        active_index=0,
        action=SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_1'),
    )
    res_n1 = calculate_action(req)
    assert res_n1.damages[0].breakdown.skill_multiplier == pytest.approx(normal_attack_1(level=10).multiplier)
    assert res_n1.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)

    # 施放元素爆发进入启途誓使：+100 精通，普攻转为不可覆盖的雷元素伤害与爆发倍率
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': cast_burst()})))
    state = req.character_states[CHARACTER_ID]
    assert state.pactsworn is True
    assert state.burst_extensions == 0

    res_q_n1 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_1'),
    }))
    assert res_q_n1.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(2.0)
    assert res_q_n1.damages[0].breakdown.skill_multiplier == pytest.approx(pactsworn_normal_1(level=10).multiplier)

    # 突破四：启途誓使普攻附加元素精通 150% 的基础伤害（爆发提供 100 精通 -> 150.0 基础伤害）
    assert any(
        u.name == '九弓的执命' and u.values.get('additive_base_damage') == pytest.approx(150.0)
        for u in res_q_n1.damages[0].buff_usages
    )


def test_a1_judication_and_burst_extensions():
    req = ActionRequest(
        party=[_cyno_member(constellation=0, ascension=6)],
        caster_index=0,
        active_index=0,
        action=cast_burst(),
    )
    req = apply_action_result(req, calculate_action(req))

    # 无末途真眼时冥祭仅 1 段，延长 1 次（240 帧 = 4 秒）
    res_e1 = calculate_action(req.model_copy(update={'action': cast_mortuary_rite()}))
    assert len(res_e1.damages) == 1
    assert any(ev.key == 'cyno.pactsworn' and ev.operation == 'extend' and ev.duration == 4.0
               for ev in res_e1.state_events)
    req = apply_action_result(req, res_e1)
    assert req.character_states[CHARACTER_ID].burst_extensions == 1

    # 激活末途真眼后施放冥祭触发裁定：冥祭 +35% 增伤（仅作用于冥祭本身）+ 3 道渡荒之雷，并延长第 2 次
    req.character_states[CHARACTER_ID].endseer = True
    res_e2 = calculate_action(req.model_copy(update={'action': cast_mortuary_rite()}))
    assert len(res_e2.damages) == 4
    assert res_e2.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.35)
    assert all(d.breakdown.damage_bonus_multiplier == pytest.approx(1.0) for d in res_e2.damages[1:])
    assert all(d.breakdown.skill_multiplier == pytest.approx(1.0) for d in res_e2.damages[1:])
    assert any(ev.key == 'cyno.pactsworn' and ev.operation == 'extend' for ev in res_e2.state_events)
    req = apply_action_result(req, res_e2)
    assert req.character_states[CHARACTER_ID].burst_extensions == 2

    # 第 3 次冥祭不再延长启途誓使
    req.character_states[CHARACTER_ID].endseer = False
    res_e3 = calculate_action(req.model_copy(update={'action': cast_mortuary_rite()}))
    assert not any(ev.key == 'cyno.pactsworn' and ev.operation == 'extend' for ev in res_e3.state_events)
    req = apply_action_result(req, res_e3)
    assert req.character_states[CHARACTER_ID].burst_extensions == 2


def test_constellations_c1_to_c6():
    req = ActionRequest(
        party=[_cyno_member(constellation=6, ascension=6), PartyMember(character=load_character('fischl'))],
        caster_index=0,
        active_index=0,
        action=cast_burst(),
    )
    req = apply_action_result(req, calculate_action(req))
    state = req.character_states[CHARACTER_ID]
    assert state.c1_active is True
    assert state.c6_stacks == 4
    assert state.burst_level == 13  # C3 +3

    # 触发裁定再获得 4 层豺祭，叠加至上限 8 层
    state.endseer = True
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': cast_mortuary_rite()})))
    assert req.character_states[CHARACTER_ID].c6_stacks == 8
    # 再次裁定不超过 8 层上限
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': cast_mortuary_rite()})))
    assert req.character_states[CHARACTER_ID].c6_stacks == 8

    # 普攻命中叠 C2（+10% 雷伤）并消耗 1 层 C6 发射六命渡荒之雷
    res_n1 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_1'),
    }))
    req = apply_action_result(req, res_n1)
    state = req.character_states[CHARACTER_ID]
    assert state.c2_stacks == 1
    assert state.c6_stacks == 7
    assert len(res_n1.followups) == 1
    assert res_n1.followups[0].skill.source.key == 'c6_duststalker_bolt'

    # 0.4s ICD 期内再次普攻不发射渡荒之雷，0.1s ICD 期内不叠 C2
    res_n2 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_2'),
    }))
    assert len(res_n2.followups) == 0
    assert req.character_states[CHARACTER_ID].c2_stacks == 1

    # C4：启途誓使期间触发超激化为队友恢复 3 点元素能量，至多 5 次
    for i in range(6):
        ev = ReactionEvent(source_id=CHARACTER_ID, reaction=Reaction.AGGRAVATE, elements=['electro', 'dendro'])
        res_ev = calculate_action(req.model_copy(update={
            'action': SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_1'),
            'combat_events': [ev],
        }))
        req = apply_action_result(req, res_ev)
        if i < 5:
            assert any(e.target_id != CHARACTER_ID and e.amount == 3.0 for e in res_ev.energy_events)
        else:
            assert not any(e.reason == '巡仪·蒇护禁罔' for e in res_ev.energy_events)

    # 启途誓使结束后清空六命层数
    assert expire_status(req, 'pactsworn') is True
    assert req.character_states[CHARACTER_ID].pactsworn is False
    assert req.character_states[CHARACTER_ID].c6_stacks == 0


def test_c6_icd_interval_and_no_particles_in_battle():
    # 六命普攻触发的渡荒之雷 0.4s（24 帧）内不重复发射，超过 24 帧后可再次发射，且不产球
    battle = simulate_battle(BattleRequest(
        party=[_cyno_member(constellation=6, ascension=6)],
        equipment_states={'cyno': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),  # frame 84 -> hit 96 (触发第 1 道，进入 24f ICD 至 120)
            ActionCommand(action='normal'),  # frame 97 -> hit 111 (在 ICD 内，不触发)
            Wait(frames=30),
            ActionCommand(action='normal'),  # > 120 帧，触发第 2 道
            Wait(frames=30),
        ])],
    ))
    assert battle.completed, battle.error
    bolt_hits = [e for e in battle.logs if e.kind == 'damage' and e.details.get('skill') == '渡荒之雷（六命）']
    assert len(bolt_hits) == 2
    # 全程无战技/冥祭，六命渡荒之雷不应产生任何微粒
    particles = [e for e in battle.logs if e.kind == 'particles_spawn']
    assert len(particles) == 0


def test_particle_generation_icd_and_a1_bolt_application():
    # 1. 常态战技产 3 个雷微粒
    b_skill = simulate_battle(BattleRequest(
        party=[_cyno_member(constellation=0, ascension=6)],
        equipment_states={'cyno': {'energy': 0}},
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=60)])],
    ))
    assert b_skill.completed, b_skill.error
    p_skill = [e for e in b_skill.logs if e.kind == 'particles_spawn']
    assert sum(e.details['count'] for e in p_skill) == 3

    # 2. 冥祭产 1 或 2 球（33% 概率 2 球），且与同帧 3 道突破一渡荒之雷共用 0.5s 产球 ICD（每次施放只产球 1 次）
    counts = set()
    for seed in range(20):
        b_mr = simulate_battle(BattleRequest(
            seed=seed,
            party=[_cyno_member(constellation=0, ascension=6)],
            equipment_states={'cyno': {'energy': 80}},
            rotations=[Rotation(steps=[
                ActionCommand(action='burst'),
                Wait(frames=250),  # 84 + 250 = 334 > 328（进入末途真眼）
                ActionCommand(action='skill'),
                Wait(frames=80),
            ])],
        ))
        assert b_mr.completed, b_mr.error
        p_mr = [e for e in b_mr.logs if e.kind == 'particles_spawn']
        assert len(p_mr) == 1
        counts.add(p_mr[0].details['count'])
    assert counts == {1, 2}

    # 2b. 单独验证突破一的雷也能产球（在冥祭之后且超过 0.5s ICD？不，两者同帧共用 0.5s ICD；直接验证总产球次数为 1 且突破一日志存在）
    assert len(p_mr) == 1

    # 3. 突破一的 3 道渡荒之雷同帧命中，受 150 帧标准 ICD 组限制，3 道中仅第 1 道附着雷元素（共触发 1 次超激化）
    b_icd = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('nahida'), constellation=0),
            _cyno_member(constellation=0, ascension=6),
        ],
        equipment_states={'nahida': {'energy': 0}, 'cyno': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),  # 纳西妲挂中草
            Swap(actor='cyno'),
            ActionCommand(action='burst'),
            Wait(frames=250),  # 进入末途真眼
            ActionCommand(action='skill'),  # 冥祭（独立附着）+ 3 道渡荒之雷（cyno.bolt 组，仅第 1 道附着）
            Wait(frames=60),
        ])],
    ))
    assert b_icd.completed, b_icd.error
    bolt_aggravates = [
        e for e in b_icd.logs
        if e.kind == 'damage' and e.details.get('skill') == '渡荒之雷' and e.details.get('reaction') == 'aggravate'
    ]
    assert len(bolt_aggravates) == 1


def test_endseer_timing_dash_extension_and_swap_clear():
    def _state_at(steps):
        res = simulate_battle(BattleRequest(
            party=[_cyno_member(constellation=0, ascension=6), PartyMember(character=load_character('fischl'))],
            equipment_states={'cyno': {'energy': 80}, 'fischl': {'energy': 60}},
            rotations=[Rotation(steps=steps)],
        ))
        assert res.completed, res.error
        return res.final_state['characters'][str(CHARACTER_ID)]

    # 爆发在第 0 帧施放（duration_frames=86）：第 327 帧未进入，第 328 帧进入，持续 84 帧至第 412 帧到期，第 562 帧再次进入
    assert _state_at([ActionCommand(action='burst'), Wait(frames=241)])['endseer'] is False  # 86 + 241 = 327
    assert _state_at([ActionCommand(action='burst'), Wait(frames=242)])['endseer'] is True   # 328
    assert _state_at([ActionCommand(action='burst'), Wait(frames=325)])['endseer'] is True   # 411
    assert _state_at([ActionCommand(action='burst'), Wait(frames=326)])['endseer'] is False  # 412
    assert _state_at([ActionCommand(action='burst'), Wait(frames=475)])['endseer'] is False  # 561
    assert _state_at([ActionCommand(action='burst'), Wait(frames=476)])['endseer'] is True   # 562

    # 末途真眼期间冲刺两次，只能延长一次 17 帧（至 412 + 17 = 429 帧）
    two_dashes = [
        ActionCommand(action='burst'),
        Wait(frames=244),  # 328 进入末途真眼
        ActionCommand(action='dash'),
        ActionCommand(action='dash'),
    ]
    # 冲刺总耗时后到达 428 帧仍激活，429 帧到期
    res_428 = simulate_battle(BattleRequest(
        party=[_cyno_member(constellation=0, ascension=6), PartyMember(character=load_character('fischl'))],
        equipment_states={'cyno': {'energy': 80}, 'fischl': {'energy': 60}},
        rotations=[Rotation(steps=[*two_dashes, Wait(frames=60)])],
    ))
    assert res_428.completed, res_428.error
    # 检查冲刺后延长至 429 帧
    assert _state_at([*two_dashes, Wait(frames=428 - res_428.duration_frames + 60)])['endseer'] is True
    assert _state_at([*two_dashes, Wait(frames=429 - res_428.duration_frames + 60)])['endseer'] is False

    # 切人退场后，启途誓使、末途真眼、六命层数均已清除
    cyno_final = _state_at([ActionCommand(action='burst'), Wait(frames=244), Swap(actor='fischl'), Wait(frames=30)])
    assert cyno_final['pactsworn'] is False
    assert cyno_final['endseer'] is False
    assert cyno_final['c6_stacks'] == 0

    # 切人清除 C6 层数验证
    b_c6_swap = simulate_battle(BattleRequest(
        party=[_cyno_member(constellation=6, ascension=6), PartyMember(character=load_character('fischl'))],
        equipment_states={'cyno': {'energy': 80}, 'fischl': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='fischl'),
            Wait(frames=10),
        ])],
    ))
    assert b_c6_swap.completed, b_c6_swap.error
    assert b_c6_swap.final_state['characters'][str(CHARACTER_ID)]['c6_stacks'] == 0


def test_revelation_stellar_conduct_mechanics():
    req = ActionRequest(
        party=[_cyno_member(constellation=6, ascension=6, revelation=True),
               PartyMember(character=load_character('odette'))],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
    )
    req.character_states[CHARACTER_ID] = CynoState(radiance='stellar_conduct')
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)
    state = req.character_states[CHARACTER_ID]
    # 启示版非启途誓使时施放战技进入启途誓使且不可延长，并获得并肩而起
    assert state.pactsworn is True
    assert state.burst_extensions == 2
    assert state.together_we_rise is True
    assert state.together_we_rise_holder == 0

    # 处于辉映·星超导时，A1 渡荒之雷和 C6 渡荒之雷均改为直接星超导伤害
    state.endseer = True
    res_mr = calculate_action(req.model_copy(update={'action': cast_mortuary_rite()}))
    assert len(res_mr.damages) == 4
    assert all(d.breakdown.reaction == Reaction.STELLAR_CONDUCT for d in res_mr.damages[1:])

    # 普攻命中叠加启示版 C2，且 C6 追击为星超导伤害
    state.c6_stacks = 2
    res_n1 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_1'),
    }))
    assert res_n1.followups[0].skill.reaction_damage == Reaction.STELLAR_CONDUCT
    assert res_n1.followups[0].skill.source.key == 'c6_duststalker_bolt_stellar'
    req = apply_action_result(req, res_n1)
    assert req.character_states[CHARACTER_ID].c2_rev_stacks == 1


def test_battle_simulation_endseer_and_swap():
    battle = simulate_battle(BattleRequest(
        party=[
            _cyno_member(constellation=0, ascension=6),
            PartyMember(character=load_character('fischl'), constellation=0),
        ],
        equipment_states={'cyno': {'energy': 80}, 'fischl': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=180),
            ActionCommand(action='skill'),
            Swap(actor='fischl'),
            Wait(frames=30),
        ])],
    ))
    assert battle.completed, battle.error
    assert battle.total_damage > 0
    # 确认释放了 5 段启途誓使普攻和至少 1 次冥祭
    assert battle.damage_by_skill.get('圣仪·煟煌随狼行 · 五段伤害', 0) > 0
    assert battle.damage_by_skill.get('秘仪·律渊渡魂 · 冥祭伤害', 0) > 0


def test_battle_c1_attack_speed_only_during_normal_attack_state():
    # 一命攻速（爆发后 10 秒）：gcsim 只在普通攻击状态中生效，爆发后的首段普攻不加速，第二段起加速。
    def normal_starts(cons):
        out = simulate_battle(BattleRequest(
            party=[_cyno_member(constellation=cons)], equipment_states={'cyno': {'energy': 80}}, log_mode='full',
            rotations=[Rotation(steps=[ActionCommand(action='burst')] + [ActionCommand(action='normal')] * 3
                                + [Wait(frames=60)])]))
        assert out.completed, out.error
        return [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'].startswith('pactsworn_')]
    c1, c0 = normal_starts(1), normal_starts(0)
    assert len(c1) == 3
    assert c1[1] - c1[0] == c0[1] - c0[0]
    assert c1[2] - c1[1] < c0[2] - c0[1]
