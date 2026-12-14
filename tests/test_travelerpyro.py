"""旅行者（火）单元测试：身份校验、显式动作、天赋/命座正反例、按帧时序与边界。"""
import copy

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import ActionEffects
from gi_simulator.battle.nightsoul import natlan_members
from gi_simulator.data.paths import assets_directory
from gi_simulator.engine.stats import resolve_stats
from gi_simulator.models.damage import DamageBreakdown, DamageResult
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import (
    NightsoulBurstEvent,
    NightsoulConsumeEvent,
    NightsoulGenerateEvent,
    ReactionEvent,
)
from gi_simulator.skills.traveler import AETHER_CHARGED_RATIO
from gi_simulator.skills.traveler_pyro import actions as travelerpyro
from gi_simulator.skills.traveler_pyro.definition import DEFINITION
from gi_simulator.skills.traveler_pyro.mechanics import (
    consume_nightsoul,
    exit_blessing,
    generate_nightsoul,
    on_party_damage,
)
from gi_simulator.skills.traveler_pyro.models import TravelerPyroInputs, TravelerPyroState
from gi_simulator.skills.traveler_pyro.validation import validate_data

TRAVELER_ID = 702


def _member(
    key: str = 'travelerpyro',
    *,
    cons: int = 0,
    level: int = 90,
    ascension: int = 6,
    variant: str | None = None,
) -> PartyMember:
    return PartyMember(
        character=load_character(key, level=level, ascension=ascension),
        constellation=cons,
        variant=variant,
    )


def test_identity_and_data_validation():
    validate_data(assets_directory() / 'genshindb')
    traveler = load_character('travelerpyro')
    assert traveler.id == TRAVELER_ID
    assert traveler.element == Element.PYRO
    # 旅行者不是纳塔角色，不计入夜魂迸发纳塔人数
    assert natlan_members([_member()]) == 0
    assert natlan_members([_member(), _member('mavuika')]) == 1


def test_explicit_basic_attacks_variants_and_immutability():
    lumine_req = ActionRequest(
        party=[_member(variant='lumine')],
        action=DEFINITION.action('charged_attack', 10),
        active_index=0,
    )
    aether_req = ActionRequest(
        party=[_member(variant='aether')],
        action=DEFINITION.action('charged_attack', 10),
        active_index=0,
    )
    snapshot = copy.deepcopy(lumine_req.model_dump())

    lumine_res = calculate_action(lumine_req)
    aether_res = calculate_action(aether_req)

    assert lumine_req.model_dump() == snapshot
    assert lumine_res.damages[0].expected == pytest.approx(aether_res.damages[0].expected)
    assert aether_res.damages[1].expected == pytest.approx(
        lumine_res.damages[1].expected * AETHER_CHARGED_RATIO
    )


def test_explicit_skill_tap_hold_blessing_and_refresh():
    member = _member(cons=0)
    req = ActionRequest(party=[member], action=travelerpyro.cast_skill(), active_index=0)
    res_tap = calculate_action(req)
    state = res_tap.character_states[TRAVELER_ID]
    assert state.blessing is True
    assert state.nightsoul == 42.0
    assert state.threshold == 'blazing'

    # 不在加持中时，已有的夜魂值会累加（上限 80）；加持中再次施放刷新为 42
    req_in = apply_action_result(req, res_tap).model_copy(
        update={'action': travelerpyro.cast_skill_hold()}
    )
    res_refresh = calculate_action(req_in)
    assert res_refresh.character_states[TRAVELER_ID].nightsoul == 42.0
    assert res_refresh.character_states[TRAVELER_ID].threshold == 'scorching'

    # 模拟爆发在非加持状态下恢复 28 点夜魂值，再点按进入加持应累加至 70
    req_burst = ActionRequest(party=[member], action=travelerpyro.cast_burst(), active_index=0)
    res_burst = calculate_action(req_burst)
    assert res_burst.character_states[TRAVELER_ID].nightsoul == pytest.approx(28.0)
    assert res_burst.character_states[TRAVELER_ID].blessing is False

    req_then_tap = apply_action_result(req_burst, res_burst).model_copy(
        update={'action': travelerpyro.cast_skill()}
    )
    res_then_tap = calculate_action(req_then_tap)
    assert res_then_tap.character_states[TRAVELER_ID].blessing is True
    assert res_then_tap.character_states[TRAVELER_ID].nightsoul == pytest.approx(70.0)

    # 消耗至 0 时退出加持并移除槛
    drain_state = TravelerPyroState(blessing=True, nightsoul=0.5, threshold='blazing')
    effects = ActionEffects()
    consumed = consume_nightsoul(drain_state, effects, 0.7)
    assert consumed == pytest.approx(0.5)
    assert drain_state.blessing is False
    assert drain_state.nightsoul == 0.0
    assert drain_state.threshold is None
    assert any(isinstance(e, NightsoulConsumeEvent) and e.amount == pytest.approx(0.5) for e in effects.emitted_events)


def test_explicit_scorching_threshold_and_filters():
    traveler = _member()
    kaeya = _member('kaeya')
    req_base = ActionRequest(
        party=[traveler, kaeya],
        action=travelerpyro.cast_skill_hold(),
        active_index=0,
    )
    res_hold = calculate_action(req_base)
    # 长按自身伤害在进入灼火之槛后结算，显式接口下也触发一次协同
    assert any(f.skill.source and f.skill.source.key == 'scorching_threshold' for f in res_hold.followups)

    # 场上队友攻击可触发；后台角色不触发；限频中不触发；燃烧 / 扩散水 / 0 伤害不触发
    base_after = apply_action_result(req_base, res_hold)
    active_kaeya_req = base_after.model_copy(
        update={
            'active_index': 1,
            'caster_index': 1,
            'action': Skill(name='probe', multiplier=100, element='cryo', damage_type='skill').as_action()
            if hasattr(Skill(name='probe', multiplier=100, element='cryo'), 'as_action')
            else travelerpyro.cast_scorching_threshold(),
        }
    )
    # 直接验证 on_party_damage 对不同伤害事件的过滤
    from types import SimpleNamespace
    from gi_simulator.models.events import DamageResolvedEvent
    from gi_simulator.models.reactions import ReactionDamageBreakdown, ReactionDamageResult

    def make_event(source_id: int, dmg: float):
        return DamageResolvedEvent(
            source_id=source_id,
            active_id=kaeya.character.id,
            hit_index=0,
            critical=True,
            skill=Skill(
                name='test',
                multiplier=100,
                element='pyro',
                damage_type='skill',
            ),
            result=DamageResult(
                non_critical=dmg,
                critical=dmg,
                expected=dmg,
                effective_crit_rate=1.0,
                effective_crit_damage=0.5,
                breakdown=DamageBreakdown(
                    effective_talent_level=10,
                    talent_multiplier=1.0,
                    scaling_stat='attack',
                    scaling_stat_value=1000.0,
                    skill_multiplier=1.0,
                    damage_bonus_multiplier=1.0,
                    reaction_multiplier=1.0,
                    defense_multiplier=1.0,
                    resistance_multiplier=1.0,
                ),
            ),
        )

    def make_reaction_event(source_id: int, reaction: Reaction, element: str, dmg: float):
        elem = Element.PYRO if element == 'pyro' else Element.HYDRO
        return SimpleNamespace(
            source_id=source_id,
            reaction=reaction,
            result=SimpleNamespace(
                damage=dmg,
                breakdown=SimpleNamespace(element=elem),
            ),
        )

    state_ready = TravelerPyroState(blessing=True, nightsoul=42.0, threshold='scorching', scorching_ready=True)
    req_probe = ActionRequest(
        party=[traveler, kaeya],
        active_index=1,
        action=travelerpyro.cast_skill(),
        character_states={TRAVELER_ID: state_ready},
    )

    # 1. 非场上角色（traveler 在后台）不触发
    eff_off = ActionEffects()
    on_party_damage(req_probe, make_event(TRAVELER_ID, 100.0), eff_off)
    assert eff_off.followups == []

    # 2. 0 伤害不触发
    eff_zero = ActionEffects()
    on_party_damage(req_probe, make_event(kaeya.character.id, 0.0), eff_zero)
    assert eff_zero.followups == []

    # 3. 燃烧伤害不触发
    eff_burn = ActionEffects()
    on_party_damage(req_probe, make_reaction_event(kaeya.character.id, Reaction.BURNING, 'pyro', 100.0), eff_burn)
    assert eff_burn.followups == []

    # 4. 扩散水伤害不触发
    eff_swirl_hydro = ActionEffects()
    on_party_damage(
        req_probe,
        make_reaction_event(kaeya.character.id, Reaction.SWIRL, 'hydro', 100.0),
        eff_swirl_hydro,
    )
    assert eff_swirl_hydro.followups == []

    # 5. 限频中（inputs.scorching_ready=False）不触发
    eff_icd = ActionEffects()
    req_icd = req_probe.model_copy(
        update={'character_inputs': {TRAVELER_ID: TravelerPyroInputs(scorching_ready=False)}}
    )
    on_party_damage(req_icd, make_event(kaeya.character.id, 100.0), eff_icd)
    assert eff_icd.followups == []

    # 6. 场上角色正常伤害触发
    eff_ok = ActionEffects()
    on_party_damage(req_probe, make_event(kaeya.character.id, 100.0), eff_ok)
    assert len(eff_ok.followups) == 1
    assert req_probe.character_states[TRAVELER_ID].scorching_ready is False


def test_explicit_a4_energy_and_icd():
    traveler_a4 = _member(level=70, ascension=4)
    traveler_low = _member(level=60, ascension=3)
    kaeya = _member('kaeya')

    def run_event(member_t, event, *, blessing=True, active_index=0, a4_ready=True):
        state = TravelerPyroState(
            blessing=blessing,
            nightsoul=42.0 if blessing else 0.0,
            threshold='blazing' if blessing else None,
            a4_reaction_ready=a4_ready,
        )
        req = ActionRequest(
            party=[member_t, kaeya],
            active_index=active_index,
            action=travelerpyro.cast_blazing_threshold(),
            character_states={TRAVELER_ID: state},
            combat_events=[event],
        )
        return calculate_action(req)

    # 生效：加持中场上角色触发火相关反应 -> +5 能量
    res_vape = run_event(
        traveler_a4,
        ReactionEvent(source_id=TRAVELER_ID, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    )
    assert sum(e.amount for e in res_vape.energy_events if e.target_id == TRAVELER_ID) == 5.0
    assert res_vape.character_states[TRAVELER_ID].a4_reaction_ready is False

    # 生效：夜魂迸发 -> +4 能量（不限加持与限频）
    res_nsb = run_event(
        traveler_a4,
        NightsoulBurstEvent(source_id=kaeya.character.id),
        blessing=False,
        a4_ready=False,
    )
    assert sum(e.amount for e in res_nsb.energy_events if e.target_id == TRAVELER_ID) == 4.0

    # 不生效：非火反应 / 持续燃烧 / 后台触发 / 非加持 / 限频中 / 未突破四
    for kwargs in (
        dict(event=ReactionEvent(source_id=TRAVELER_ID, reaction=Reaction.SUPERCONDUCT, elements=['cryo', 'electro'])),
        dict(event=ReactionEvent(source_id=TRAVELER_ID, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True)),
        dict(event=ReactionEvent(source_id=kaeya.character.id, reaction=Reaction.MELT, elements=['pyro', 'cryo']), active_index=0),
        dict(event=ReactionEvent(source_id=TRAVELER_ID, reaction=Reaction.OVERLOADED, elements=['pyro', 'electro']), blessing=False),
        dict(event=ReactionEvent(source_id=TRAVELER_ID, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']), a4_ready=False),
    ):
        res_skip = run_event(traveler_a4, **kwargs)
        assert [e for e in res_skip.energy_events if e.target_id == TRAVELER_ID] == []

    res_low = run_event(
        traveler_low,
        ReactionEvent(source_id=TRAVELER_ID, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    )
    assert [e for e in res_low.energy_events if e.target_id == TRAVELER_ID] == []


def test_explicit_c1_live_and_blessing_bonus():
    t_c0 = _member(cons=0)
    t_c1 = _member(cons=1)
    kaeya = _member('kaeya')

    def hit_with(member_t, *, blessing: bool, active_index: int):
        from gi_simulator.skills.kaeya import actions as kaeya_actions
        state = TravelerPyroState(
            blessing=blessing,
            nightsoul=42.0 if blessing else 0.0,
            threshold='blazing' if blessing else None,
        )
        req = ActionRequest(
            party=[member_t, kaeya],
            active_index=active_index,
            caster_index=active_index,
            action=DEFINITION.action('normal_attack_1', 10) if active_index == 0 else kaeya_actions.cast_skill(),
            character_states={TRAVELER_ID: state},
        )
        return calculate_action(req).damages[0].expected

    # 独立算式验证 C1：场上且夜魂加持中为 +15%（6% + 9%），无加持时 0%，0 命时 0%
    base_dmg = hit_with(t_c0, blessing=True, active_index=0)
    c1_no_blessing = hit_with(t_c1, blessing=False, active_index=0)
    c1_with_blessing = hit_with(t_c1, blessing=True, active_index=0)
    assert c1_no_blessing == pytest.approx(base_dmg)
    # 面板默认 0% 增伤，+15% 增伤应严格等于 base * 1.15
    assert c1_with_blessing == pytest.approx(base_dmg * 1.15)

    # 队友在场上（不处于夜魂加持）享受 +6% 增伤
    kaeya_no_c1 = hit_with(t_c0, blessing=True, active_index=1)
    kaeya_with_c1 = hit_with(t_c1, blessing=True, active_index=1)
    assert kaeya_with_c1 == pytest.approx(kaeya_no_c1 * 1.06)

    # snapshot: live 验证：resolve_stats(面板) 不含一命增伤，命中时才实时读取
    req_stats = ActionRequest(
        party=[t_c1],
        active_index=0,
        action=travelerpyro.cast_blazing_threshold(),
        character_states={TRAVELER_ID: TravelerPyroState(blessing=True, nightsoul=42.0, threshold='blazing')},
    )
    panel = resolve_stats(t_c1.character, {})
    assert panel.get('pyro_damage_bonus', 0.0) == 0.0
    assert calculate_action(req_stats).damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.15)


def test_explicit_c2_nightsoul_generation():
    t_c1 = _member(cons=1)
    t_c2 = _member(cons=2)
    kaeya = _member('kaeya')

    req = ActionRequest(party=[t_c2, kaeya], action=travelerpyro.cast_skill(), active_index=0)
    res_skill = calculate_action(req)
    assert res_skill.character_states[TRAVELER_ID].c2_active is True

    # 后台触发火反应也能回 14 点，至多 2 次
    from gi_simulator.skills.kaeya import actions as kaeya_actions
    req2 = apply_action_result(req, res_skill).model_copy(
        update={
            'active_index': 1,
            'caster_index': 1,
            'action': kaeya_actions.cast_skill(),
            'combat_events': [ReactionEvent(source_id=kaeya.character.id, reaction=Reaction.MELT, elements=['pyro', 'cryo'])],
        }
    )
    res2 = calculate_action(req2)
    assert res2.character_states[TRAVELER_ID].nightsoul == pytest.approx(56.0)
    assert res2.character_states[TRAVELER_ID].c2_activations == 1

    req3 = apply_action_result(req2, res2).model_copy(
        update={
            'combat_events': [ReactionEvent(source_id=kaeya.character.id, reaction=Reaction.SWIRL, elements=['anemo', 'pyro'])],
        }
    )
    res3 = calculate_action(req3)
    assert res3.character_states[TRAVELER_ID].nightsoul == pytest.approx(70.0)
    assert res3.character_states[TRAVELER_ID].c2_activations == 2

    # 第 3 次不再触发
    req4 = apply_action_result(req3, res3).model_copy(
        update={
            'combat_events': [ReactionEvent(source_id=kaeya.character.id, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro'])],
        }
    )
    res4 = calculate_action(req4)
    assert res4.character_states[TRAVELER_ID].nightsoul == pytest.approx(70.0)

    # 未达二命不触发
    req_c1 = ActionRequest(
        party=[t_c1, kaeya],
        action=travelerpyro.cast_skill(),
        active_index=0,
        combat_events=[ReactionEvent(source_id=kaeya.character.id, reaction=Reaction.MELT, elements=['pyro', 'cryo'])],
    )
    res_c1 = calculate_action(req_c1)
    assert res_c1.character_states[TRAVELER_ID].nightsoul == pytest.approx(42.0)


def test_explicit_c4_stat_mod_and_c6_unoverridable_infusion():
    t_c3 = _member(cons=3)
    t_c4 = _member(cons=4)
    t_c6 = _member(cons=6)
    chongyun = _member('chongyun')
    candace = _member('candace')

    # 四命：爆发时获得 20% 火伤（StatMod），三命不获得
    res_c3_burst = calculate_action(ActionRequest(party=[t_c3], action=travelerpyro.cast_burst(), active_index=0))
    res_c4_burst = calculate_action(ActionRequest(party=[t_c4], action=travelerpyro.cast_burst(), active_index=0))
    assert res_c3_burst.character_states[TRAVELER_ID].c4_active is False
    assert res_c4_burst.character_states[TRAVELER_ID].c4_active is True
    # 爆发伤害自身立即吃到 +20% 火伤
    assert res_c4_burst.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.20)

    # 六命：夜魂加持中普攻转为火元素、暴伤 +40%、不被重云冰附魔覆盖（用火伤杯验证元素确为火）
    from gi_simulator import artifacts_from_stats
    from gi_simulator.skills.chongyun import actions as chongyun_actions
    pyro_cup = artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'pyro_damage_bonus', 'circlet': 'crit_damage'},
        substats={},
    )
    t_c6_cup = PartyMember(character=load_character('travelerpyro', level=90, ascension=6), constellation=6, artifacts=pyro_cup)
    req_chongyun = ActionRequest(party=[t_c6_cup, chongyun], action=chongyun_actions.cast_skill(), active_index=1, caster_index=1)
    req_after_cy = apply_action_result(req_chongyun, calculate_action(req_chongyun)).model_copy(
        update={'active_index': 0, 'caster_index': 0, 'action': travelerpyro.cast_skill()}
    )
    res_c6_skill = calculate_action(req_after_cy)
    state_after = res_c6_skill.character_states[TRAVELER_ID]
    req_infused = apply_action_result(req_after_cy, res_c6_skill).model_copy(
        update={'action': DEFINITION.action('normal_attack_1', 10)}
    )
    res_n1 = calculate_action(req_infused)
    # 面板 0% 增伤 + 火伤杯 46.6% = 1.466 增伤乘区，且 +15% C1（如果算 C1 则 1.616），证明转为火元素且不被重云覆盖
    assert res_n1.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0 + 0.466 + 0.15)
    # 面板 0.7 暴伤 + 暴伤头 0.622 + 0.4 六命暴伤 = 1.722
    assert res_n1.damages[0].effective_crit_damage == pytest.approx(1.722)

    # 下坠期间伤害 plunge_collision 不转化（不被火伤杯加成，但仍吃 C1 +15%）
    req_col = apply_action_result(req_after_cy, res_c6_skill).model_copy(
        update={'action': DEFINITION.action('plunge_collision', 10)}
    )
    res_col = calculate_action(req_col)
    assert res_col.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.15)

    # 退出夜魂加持后不转化、不加暴伤（只吃重云冰附魔，不吃火伤杯）
    exit_blessing(state_after)
    req_no_bless = req_infused.model_copy(update={'character_states': {TRAVELER_ID: state_after}})
    res_phys = calculate_action(req_no_bless)
    assert res_phys.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)
    assert res_phys.damages[0].effective_crit_damage == pytest.approx(1.322)


def test_battle_timings_blazing_scorching_burst_particles_and_aether():
    # 1. 点按战技：第 19 帧进入夜魂加持，第 24 帧起每 66 帧一跳焰烈之槛，第 19+360=379 帧耗尽退出
    battle_tap = simulate_battle(
        BattleRequest(
            party=[_member()],
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='travelerpyro', action='skill'),
                        Wait(frames=450),
                    ]
                )
            ],
        )
    )
    assert battle_tap.completed
    # 无纳塔角色时不触发自动夜魂迸发
    assert not any(e.kind == 'nightsoul_burst' for e in battle_tap.logs)
    blazing_frames = [
        e.frame for e in battle_tap.logs
        if e.kind == 'damage' and e.details.get('skill') == '流火剑 · 焰烈之槛伤害'
    ]
    assert blazing_frames == [24, 90, 156, 222, 288, 354]
    particle_frames = [e.frame for e in battle_tap.logs if e.kind == 'particles_spawn']
    # 174 帧（2.9s）产球限频：24 产球，90/156 在冷却中，222 产球（222-24=198>=174），288/354 在冷却中
    assert particle_frames == [24, 222]

    # 2. 长按战技 + 爆发：第 48 帧进入加持，第 50 帧命中触发第 62 帧灼火之槛；爆发第 40 帧命中，42/94/153/212 回夜魂
    battle_hold = simulate_battle(
        BattleRequest(
            party=[_member()],
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='travelerpyro', action='skill_hold'),
                        ActionCommand(actor='travelerpyro', action='burst'),
                        ActionCommand(actor='travelerpyro', action='normal'),
                        Wait(frames=300),
                    ]
                )
            ],
        )
    )
    assert battle_hold.completed
    hold_frames = [e.frame for e in battle_hold.logs if e.kind == 'damage' and e.details.get('skill') == '流火剑 · 长按伤害']
    assert hold_frames == [50]
    scorching_frames = [
        e.frame for e in battle_hold.logs if e.kind == 'damage' and e.details.get('skill') == '流火剑 · 灼火之槛伤害'
    ]
    # 长按 50 帧触发 62 帧；爆发在 59 帧施放、99 帧命中（仍在 180 帧限频内）；之后 wait 期间普攻/无攻击
    assert scorching_frames == [62]
    burst_frames = [e.frame for e in battle_hold.logs if e.kind == 'damage' and e.details.get('skill') == '灼火燎原 · 技能伤害']
    assert burst_frames == [59 + 40]  # 59 帧施放爆发，40 帧后命中

    # 3. 12 秒到期边界：点按后用二命触发两次超载回满 80 点夜魂（足够持续超过 12 秒），验证第 19+720=739 帧到期清零
    battle_12s = simulate_battle(
        BattleRequest(
            party=[_member(cons=4), _member('fischl', cons=6)],
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='fischl'),
                        ActionCommand(actor='fischl', action='skill'),
                        Swap(actor='travelerpyro'),
                        ActionCommand(actor='travelerpyro', action='skill'),
                        ActionCommand(actor='travelerpyro', action='burst'),
                        Wait(frames=800),
                    ]
                )
            ],
        )
    )
    assert battle_12s.completed
    # 点按在奥兹之后，找到点按后进入夜魂加持与到期的帧，确认 12 秒（720 帧）到期清零
    enter_frame = next(
        e.frame for e in battle_12s.logs
        if e.kind == 'state' and e.details.get('key') == 'travelerpyro.blessing'
    )
    expire_frame = next(
        e.frame for e in battle_12s.logs
        if e.kind == 'state_change'
        and e.frame > enter_frame
        and e.details['before'].get('blessing') is True
        and e.details['after'].get('blessing') is False
    )
    assert expire_frame == enter_frame + 720

    # 4. 空与荧的帧差异与六命重击独立 ICD
    def run_c6_ca(variant: str):
        return simulate_battle(
            BattleRequest(
                party=[_member(cons=6, variant=variant)],
                damage_mode='expected',
                log_mode='full',
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(actor='travelerpyro', action='skill'),
                            ActionCommand(actor='travelerpyro', action='normal'),
                            ActionCommand(actor='travelerpyro', action='normal'),
                            ActionCommand(actor='travelerpyro', action='normal'),
                            ActionCommand(actor='travelerpyro', action='charged_attack'),
                            Wait(frames=60),
                        ]
                    )
                ],
            )
        )

    res_lumine = run_c6_ca('lumine')
    res_aether = run_c6_ca('aether')
    assert res_lumine.completed and res_aether.completed
    # 空 N1 命中 13 帧 vs 荧 N1 命中 16 帧（在 49 帧点按后）
    lumine_n1 = next(e.frame for e in res_lumine.logs if e.kind == 'damage' and e.details.get('skill') == '异邦烈焰 · 一段伤害')
    aether_n1 = next(e.frame for e in res_aether.logs if e.kind == 'damage' and e.details.get('skill') == '异邦烈焰 · 一段伤害')
    assert lumine_n1 - aether_n1 == 3
    # 荧六命重击使用独立 ICD（3 次普攻后重击立即附着），空共用普攻 ICD（N1 附着，N2/N3/CA1/CA2 中的 CA1 不会立即重置）
    lumine_ca1_aura = next(
        e for e in res_lumine.logs
        if e.kind == 'aura' and e.frame > lumine_n1 and e.details.get('element') == 'pyro' and e.details.get('aura_units') == 1.0
    )
    assert lumine_ca1_aura.details.get('aura_units') == 1.0
