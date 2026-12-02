"""七七：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import pathlib
import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, ReactionEvent, Rotation,
    Skill, Swap, Wait, calculate_action, load_character, load_weapon, simulate_battle,
)
from gi_simulator.models.actions import ActionEffects
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.qiqi import (
    CHARACTER_ID, DEFINITION, QiqiHitInputs, QiqiState, burst, charged_attack, expire, herald_heal,
    herald_tick, normal_attack, plunge_attack, skill, talisman_heal,
)
from gi_simulator.skills.qiqi import mechanics as qiqi_mechanics

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'qiqi'


def _member(constellation=0, ascension=6, level=None, talents=None, buffs=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(
        character=load_character('qiqi', level=lvl, ascension=ascension),
        constellation=constellation,
        talents=talents,
        buffs=buffs or [],
    )


def _request(action, *, constellation=0, ascension=6, state=None, enemy_auras=None,
             hit_inputs=None, party=None, caster_index=0, active_index=0):
    members = party or [_member(constellation=constellation, ascension=ascension)]
    kwargs = {}
    if enemy_auras is not None or hit_inputs is not None:
        kwargs['hit_contexts'] = [HitContext(
            enemy_auras=enemy_auras,
            character_inputs={CHARACTER_ID: hit_inputs} if hit_inputs else {},
        )]
    return ActionRequest(
        party=members,
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        **kwargs,
    )


def test_registration_and_upstream_data():
    reg = character_registration('qiqi')
    assert reg.key == 'qiqi'
    assert reg.energy_max == 80
    assert reg.constellation_id == 3501
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)


def test_action_builders_and_talent_upgrades():
    assert len(normal_attack(1, 10)) == 1
    assert len(normal_attack(3, 10)) == 2
    assert len(normal_attack(4, 10)) == 2
    assert len(charged_attack(10)) == 2
    assert plunge_attack('high', 10).damage_type == 'plunge'
    with pytest.raises(ValueError):
        normal_attack(6, 10)
    with pytest.raises(ValueError):
        plunge_attack('mid', 10)
    # 三命爆发 +3，五命战技 +3
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 4, 'base') == 10


def test_skill_activates_herald_and_heals_active():
    res = calculate_action(_request(skill(10)))
    assert res.character_states[CHARACTER_ID].herald_active is True
    assert len(res.damages) == 1
    assert len(res.healings) == 1
    assert res.healings[0].healing.amount > 0
    # 持续治疗显式动作
    res_heal = calculate_action(_request(herald_heal(10)))
    assert pytest.approx(res_heal.healings[0].healing.amount) == res.healings[0].healing.amount


def test_skill_on_hit_party_heal_and_a4_explicit():
    teammate = PartyMember(character=load_character('kaedeharakazuha', level=90, ascension=6))
    req = _request(
        DEFINITION.action('normal_attack_1', 10),
        state=QiqiState(herald_active=True),
        hit_inputs=QiqiHitInputs(a4_trigger=True),
        party=[_member(ascension=6), teammate],
    )
    res = calculate_action(req)
    # 全队治疗（两人均受治疗）
    assert len(res.healings) == 2
    assert {h.target_id for h in res.healings} == {CHARACTER_ID, teammate.character.id}
    # 突破四触发施加度厄真符
    assert res.character_states[CHARACTER_ID].talisman_active is True
    assert any(e.key == 'qiqi.talisman' and e.duration == 6 for e in res.state_events)


def test_a1_reaction_grants_incoming_healing_bonus_to_active():
    teammate = PartyMember(character=load_character('kaedeharakazuha', level=90, ascension=6))
    req = ActionRequest(
        party=[_member(ascension=1), teammate],
        caster_index=1,
        active_index=1,
        action=Skill(name='dummy', multiplier=0, element='none'),
        character_states={CHARACTER_ID: QiqiState(herald_active=True)},
    )
    effects = ActionEffects()
    qiqi_mechanics.on_event(
        req, ReactionEvent(source_id=teammate.character.id, reaction='swirl', elements=('anemo', 'cryo')), effects)
    assert any(e.effect_id == 'qiqi.a1' and e.target_index == 1 and e.buff.incoming_healing_bonus == pytest.approx(0.2)
               and e.duration == 8 for e in effects.applied_effects)
    # 非当前场上角色触发反应不生效
    off_effects = ActionEffects()
    qiqi_mechanics.on_event(
        req, ReactionEvent(source_id=CHARACTER_ID, reaction='superconduct', elements=('cryo', 'electro')), off_effects)
    assert not any(e.effect_id == 'qiqi.a1' for e in off_effects.applied_effects)


def test_c1_energy_on_herald_tick_only_when_talisman_active():
    res_on = calculate_action(_request(herald_tick(10), constellation=1, state=QiqiState(talisman_active=True)))
    assert len(res_on.energy_events) == 1
    assert res_on.energy_events[0].amount == 2
    assert res_on.energy_events[0].target_id == CHARACTER_ID
    # 未标记度厄真符或 0 命不回能
    res_off = calculate_action(_request(herald_tick(10), constellation=1, state=QiqiState(talisman_active=False)))
    assert not res_off.energy_events
    res_c0 = calculate_action(_request(herald_tick(10), constellation=0, state=QiqiState(talisman_active=True)))
    assert not res_c0.energy_events
    # 战技初始命中不触发一命
    res_init = calculate_action(_request(skill(10), constellation=1, state=QiqiState(talisman_active=True)))
    assert not res_init.energy_events


def test_c2_normal_and_charged_bonus_against_cryo_and_frozen():
    n_none = calculate_action(_request(DEFINITION.action('normal_attack_1', 10), constellation=2, enemy_auras=()))
    n_cryo = calculate_action(_request(DEFINITION.action('normal_attack_1', 10), constellation=2, enemy_auras=('cryo',)))
    n_frozen = calculate_action(_request(DEFINITION.action('normal_attack_1', 10), constellation=2, enemy_auras=('frozen',)))
    assert pytest.approx(n_cryo.damages[0].expected / n_none.damages[0].expected) == 1.15
    assert pytest.approx(n_frozen.damages[0].expected / n_none.damages[0].expected) == 1.15
    # 战技不受二命加成
    e_none = calculate_action(_request(skill(10), constellation=2, enemy_auras=()))
    e_cryo = calculate_action(_request(skill(10), constellation=2, enemy_auras=('cryo',)))
    assert pytest.approx(e_cryo.damages[0].expected) == e_none.damages[0].expected


def test_burst_talisman_and_expire():
    res = calculate_action(_request(burst(10)))
    assert res.character_states[CHARACTER_ID].talisman_active is True
    res_heal = calculate_action(_request(talisman_heal(10)))
    assert res_heal.healings[0].healing.amount > 0
    expired = expire(_request(skill(10), state=QiqiState(herald_active=True, talisman_active=True)), 'herald')
    assert not expired.character_states[CHARACTER_ID].herald_active
    assert expired.character_states[CHARACTER_ID].talisman_active
    expired2 = expire(expired, 'talisman')
    assert not expired2.character_states[CHARACTER_ID].talisman_active


def test_battle_skill_ticks_heals_and_early_cancel_persist():
    # 战技后第 6 帧冲刺取消仍结算第 32 帧初始命中、4 次持续治疗（32/302/572/842）与 9 次寒病鬼差伤害（96..876）。
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('qiqi'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='dash'), Wait(frames=1000)])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert out.completed, out.error
    skill_hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'skill']
    tick_hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'herald_tick']
    heal_frames = [e.frame for e in out.logs if e.kind == 'healing']
    assert skill_hits == [32]
    assert tick_hits == [96, 231, 291, 426, 486, 621, 681, 816, 876]
    assert heal_frames == [32, 302, 572, 842]
    # 标准七七战技不产球
    assert not [e for e in out.logs if e.kind == 'particles_spawn']


def test_battle_skill_snapshots_healing_and_damage_at_frame_32():
    # 讨龙英杰谭（10 秒 +48% 攻击力）覆盖七七第 32 帧锁面板；超过 10 秒到期后，持续治疗与普攻命中治疗仍锁住该攻击力。
    def run(with_ttds):
        party = [
            PartyMember(character=load_character('mona'),
                        weapon=load_weapon('thrillingtalesofdragonslayers', refinement=5) if with_ttds else None),
            PartyMember(character=load_character('qiqi')),
        ]
        return simulate_battle(BattleRequest(
            party=party,
            rotations=[Rotation(steps=[
                Swap(actor='qiqi'),  # 切入触发讨龙 10 秒（600 帧）
                ActionCommand(action='skill'),
                Wait(frames=650),  # 讨龙已到期（第 600 帧结束），此时仍在寒病鬼差 901 帧内
                ActionCommand(action='normal'),
                Wait(frames=250),
            ])],
            damage_mode='expected', log_mode='full', seed=1,
        ))
    out, base = run(True), run(False)
    assert out.completed and base.completed, (out.error, base.error)
    # 持续治疗在讨龙生效期（第 44 帧：含切人 12 帧）与到期后（第 854 帧）应完全一致，且高于无讨龙
    heals_ttds = [e.details['amount'] for e in out.logs if e.kind == 'healing' and e.frame in (44, 854)]
    heals_base = [e.details['amount'] for e in base.logs if e.kind == 'healing' and e.frame in (44, 854)]
    assert len(heals_ttds) == 2 and pytest.approx(heals_ttds[0]) == heals_ttds[1]
    assert heals_ttds[1] > heals_base[1] * 1.1
    # 讨龙到期后的普攻命中全队治疗同样锁面板，高于无讨龙（同帧可能额外触发突破四真符治疗，取全队命中治疗前两条）
    onhit_ttds = [e.details['amount'] for e in out.logs if e.kind == 'healing' and 700 < e.frame < 800][:2]
    onhit_base = [e.details['amount'] for e in base.logs if e.kind == 'healing' and 700 < e.frame < 800][:2]
    assert len(onhit_ttds) == 2 and onhit_ttds[0] == pytest.approx(onhit_ttds[1])
    assert onhit_ttds[0] > onhit_base[0] * 1.1


def test_battle_burst_talisman_heal_c1_energy_and_icd():
    # 爆发第 40 帧施加度厄真符、第 82 帧命中并立即为七七触发一次真符治疗，之后寒病鬼差每跳触发一命回能 2 点。
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('qiqi'), constellation=1),
               PartyMember(character=load_character('kaedeharakazuha'))],
        equipment_states={'qiqi': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='kaedeharakazuha'),
            ActionCommand(action='normal'),
            Wait(frames=1000),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert out.completed, out.error
    # 第 82 帧爆发伤害触发度厄真符治疗七七
    burst_heals = [e for e in out.logs if e.kind == 'healing' and e.frame == 82]
    assert len(burst_heals) == 1 and burst_heals[0].details['target'] == CHARACTER_ID
    # 一命：寒病鬼差周期伤害在度厄真符结束（第 940 帧）前命中多次，每次恢复 2 点能量
    c1_energy = [e for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '寒苦回向']
    assert len(c1_energy) >= 7 and all(e.details['after'] - e.details['before'] == 2 for e in c1_energy)


def test_battle_plunge_collision_param():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('qiqi'))],
        rotations=[Rotation(steps=[ActionCommand(action='low_plunge[collision=1]')])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert out.completed, out.error
    hits = [(e.frame, e.details.get('action')) for e in out.logs if e.kind == 'damage']
    assert hits == [(40, 'low_plunge'), (46, 'low_plunge')]


# ---- 启示版（revelation） -------------------------------------------------------------------

def _rev_member(constellation=0):
    return PartyMember(character=load_character('qiqi'), constellation=constellation, revelation=True)


def test_revelation_registration_and_explicit_burst_stellar():
    assert character_registration('qiqi').revelation
    state = QiqiState(radiance='stellar_conduct')
    res = calculate_action(_request(burst(10), party=[_rev_member()], state=state))
    assert len(res.damages) == 2
    stellar = res.damages[1]
    assert stellar.breakdown.reaction.value == 'stellar_conduct'
    # 非辉映或原版：只有爆发伤害。
    assert len(calculate_action(_request(burst(10), party=[_rev_member()], state=QiqiState())).damages) == 1
    assert len(calculate_action(_request(burst(10), state=QiqiState(radiance='stellar_conduct'))).damages) == 1
    # 星超导伤害倍率取本地数值表 combat3 param7（三命 +3 级）。
    assert DEFINITION.damage('burst_stellar', 10, 'final').multiplier == pytest.approx(5.352005)
    assert DEFINITION.damage('burst_stellar', 10, 'final').damage_type is None


def test_revelation_buffs_follow_radiance():
    from gi_simulator.skills.qiqi.mechanics import collect_buffs
    teammate = PartyMember(character=load_character('alyosha'))
    req = _request(skill(10), party=[_rev_member(2), teammate],
                   state=QiqiState(herald_active=True, radiance='stellar_conduct'))
    own = {b.name: b for b in collect_buffs(req, 0)}
    [modifier] = own['辉映·星耀'].reaction_modifiers
    assert {r.value for r in modifier.reactions} == {'superconduct', 'stellar_conduct'}
    assert modifier.damage_bonus == pytest.approx(.5)
    assert own['冰寒蚀骨·启示'].attack_percent == pytest.approx(.5)
    mate = {b.name for b in collect_buffs(req, 1)}
    assert mate == {'辉映·星耀'}
    # 辉映·星扩散：冰扩散与星扩散。
    req.character_states[CHARACTER_ID].radiance = 'stellar_swirl'
    swirl = next(b for b in collect_buffs(req, 1) if b.name == '辉映·星耀').reaction_modifiers
    assert sorted(r.value for m in swirl for r in m.reactions) == ['stellar_swirl', 'swirl']
    # 寒病鬼差不存在时没有反应增伤，二命攻击力仍在；不处于辉映或原版时没有任何加成。
    req.character_states[CHARACTER_ID].herald_active = False
    assert {b.name for b in collect_buffs(req, 0)} == {'冰寒蚀骨·启示'}
    req.character_states[CHARACTER_ID].radiance = 'none'
    assert not collect_buffs(req, 0)
    plain = _request(skill(10), constellation=2, state=QiqiState(herald_active=True, radiance='stellar_conduct'))
    assert not collect_buffs(plain, 0)


def test_revelation_c6_flat_damage_on_teammate_direct_stellar():
    teammate = PartyMember(character=load_character('alyosha'))
    stellar = Skill(name='星超导', multiplier=100, element='electro', reaction_damage='stellar_conduct')

    def hit(stacks):
        req = _request(stellar, party=[_rev_member(6), teammate], caster_index=1, active_index=1,
                       state=QiqiState(c6_stacks=stacks))
        return calculate_action(req)
    with_stack, without = hit(2), hit(0)
    assert with_stack.character_states[CHARACTER_ID].c6_stacks == 1
    assert with_stack.damages[0].expected > without.damages[0].expected
    # 爆发给予 4 层并刷新 12 秒。
    res = calculate_action(_request(burst(10), party=[_rev_member(6)], state=QiqiState()))
    assert res.character_states[CHARACTER_ID].c6_stacks == 4
    assert any(e.key == 'qiqi.c6' and e.duration == 12 for e in res.state_events)


def _rev_battle(steps, cons=0):
    party = [_rev_member(cons), PartyMember(character=load_character('fischl'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], damage_mode='expected',
                                        log_mode='full', seed=1, equipment_states={'qiqi': {'energy': 80}}))
    assert out.completed, out.error
    return out


def test_revelation_battle_cooldown_coordinated_and_particles():
    out = _rev_battle([ActionCommand(action='skill'), Swap(actor='fischl'),
                       *[ActionCommand(action='normal') for _ in range(8)], Wait(frames=700),
                       Swap(actor='qiqi'), ActionCommand(action='skill'), Wait(frames=60)])
    skills = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill']
    # 冷却 15 秒（第 3 帧起）：第二次战技在约 16 秒时可以施放。
    assert len(skills) == 2 and skills[1] - skills[0] < 1800
    cooldown = next(e for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill')
    assert cooldown.details['ready_frame'] == skills[0] + 903
    normals = {e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action', '').startswith('normal')}
    coordinated = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'coordinated']
    # 七七自身的战技初始命中（第 32 帧，七七在场）也会引发协同攻击（gcsim 同）；之后由菲谢尔的普攻命中引发，
    # 都在命中后 1 帧，同一角色 133 帧一次。
    assert coordinated[0] == skills[0] + 33
    by_fischl = [f for f in coordinated[1:] if f - 1 in normals]
    assert len(by_fischl) >= 2 and all(b - a >= 133 for a, b in zip(by_fischl, by_fischl[1:]))
    particles = [e for e in out.logs if e.kind == 'particles_spawn' and e.details.get('element') == 'cryo']
    assert particles and all(e.details['count'] == 2 for e in particles)
    assert all(b.frame - a.frame >= 361 for a, b in zip(particles, particles[1:]))
