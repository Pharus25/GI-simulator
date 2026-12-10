"""character lohen: comprehensive acceptance tests."""
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import LOHEN
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import HitContext, Talents
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.damage import DamageResult
from gi_simulator.models.events import DamageResolvedEvent, ReactionEvent
from gi_simulator.skills.lohen import actions as lohen
from gi_simulator.skills.lohen.definition import DEFINITION
from gi_simulator.skills.lohen.models import LohenHitInputs, LohenInputs, LohenState

LID = LOHEN.character_id


def _lohen_party(*, constellation=0, level=90, ascension=6, talents=None, teammates=()):
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 30, 'crit_rate': 30, 'crit_damage': 60},
    )
    members = [PartyMember(
        character=load_character('lohen', level=level, ascension=ascension),
        artifacts=artifacts,
        constellation=constellation,
        talents=talents,
    )]
    for key, t in teammates:
        members.append(PartyMember(character=load_character(key), talents=t))
    return members


def test_lohen_registration_and_data_validation():
    registration = character_registration('lohen')
    assert registration.energy_max == 60
    assert registration.constellation_id == 12901
    resolve(registration.validate_data)(genshindb_directory())


def test_lohen_multipliers_lvl1_and_lvl10():
    assert abs(lohen.normal_attack_1(level=1, level_mode='final').multiplier - 0.539917) < 1e-5
    assert abs(lohen.normal_attack_1(level=10, level_mode='final').multiplier - 1.067277) < 1e-5
    assert abs(lohen.qimou_normal_attack_1(level=1, level_mode='final').multiplier - 0.809875) < 1e-5
    assert abs(lohen.qimou_normal_attack_1(level=10, level_mode='final').multiplier - 1.600915) < 1e-5
    assert abs(lohen.skill_etched(level=1, level_mode='final').multiplier - 0.60) < 1e-5
    assert abs(lohen.skill_etched(level=10, level_mode='final').multiplier - 1.08) < 1e-5
    assert abs(lohen.burst(level=1, level_mode='final').multiplier - 1.188) < 1e-5
    assert abs(lohen.burst(level=10, level_mode='final').multiplier - 2.1384) < 1e-5


def test_lohen_qimou_joy_and_etched_skill():
    party = _lohen_party(talents=Talents(normal=10, skill=10, burst=10))
    req = ActionRequest(action=lohen.cast_skill(), party=party, character_states={LID: LohenState()})
    res = calculate_action(req)
    assert res.damages == []
    req = apply_action_result(req, res)
    assert req.character_states[LID].stance == 'qimou'
    assert req.character_states[LID].a3_active is True  # 乘兴激活

    # A3 使战技等级 +1 -> 11 级
    assert DEFINITION.action_level(req, 'combat2') == 11

    # 普攻转冰伤并积攒 17 点欢悦；joy_ready=False 时不积攒
    na_blocked = calculate_action(req.model_copy(update={
        'action': DEFINITION.action('normal_attack_1'),
        'hit_contexts': [HitContext(character_inputs={LID: LohenHitInputs(joy_ready=False)})],
    }))
    assert na_blocked.damages[0].breakdown.effective_talent_level == 11
    req = apply_action_result(req, na_blocked)
    assert req.character_states[LID].joy == 0

    for _ in range(6):
        na_res = calculate_action(req.model_copy(update={'action': DEFINITION.action('normal_attack_1')}))
        req = apply_action_result(req, na_res)
    assert req.character_states[LID].joy == 100

    # 施放镂骨彻心（4 段冰伤）
    etched_res = calculate_action(req.model_copy(update={'action': lohen.cast_skill_etched()}))
    assert len(etched_res.damages) == 4
    req = apply_action_result(req, etched_res)
    assert req.character_states[LID].joy == 0
    assert req.character_states[LID].etched_casts == 1


def test_lohen_a3_duration_depends_on_teammate_talent():
    party_low = _lohen_party(teammates=[('furina', Talents(normal=8, skill=9, burst=9))])
    req_low = ActionRequest(action=lohen.cast_skill(), party=party_low, character_states={LID: LohenState()})
    res_low = calculate_action(req_low)
    a3_ev_low = [e for e in res_low.state_events if e.key == 'a3_active'][0]
    assert a3_ev_low.duration == 9.0

    party_high = _lohen_party(teammates=[('furina', Talents(normal=8, skill=10, burst=9))])
    req_high = ActionRequest(action=lohen.cast_skill(), party=party_high, character_states={LID: LohenState()})
    res_high = calculate_action(req_high)
    a3_ev_high = [e for e in res_high.state_events if e.key == 'a3_active'][0]
    assert a3_ev_high.duration == 15.0


def test_lohen_will_to_win_a1_and_c1():
    from gi_simulator.skills.lohen.mechanics import on_party_damage
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.engine.stats import fight_value
    from enka.enums.gi import FightPropType

    party = _lohen_party(constellation=0, ascension=6, teammates=[('furina', None)])
    base_atk = fight_value(party[0].character, FightPropType.FIGHT_PROP_BASE_ATTACK)
    fid = party[1].character.id

    def _fake_dmg(amount):
        return DamageResolvedEvent(
            source_id=fid, active_id=fid, hit_index=0, critical=False,
            skill=lohen.normal_attack_1(level=10, level_mode='final'),
            result=DamageResult(
                non_critical=amount, critical=amount, expected=amount,
                effective_crit_rate=0, effective_crit_damage=0.5,
                breakdown={
                    'scaling_stat': 'attack', 'scaling_stat_value': 1000,
                    'skill_multiplier': 1.0, 'damage_bonus_multiplier': 1.0,
                    'reaction_multiplier': 1.0, 'defense_multiplier': 0.5,
                    'resistance_multiplier': 0.9,
                },
            ),
        )

    # 低伤害 -> +1 争胜
    req = ActionRequest(action=lohen.cast_skill(), party=party, character_states={LID: LohenState(stance='qimou')})
    eff = ActionEffects(damages=[])
    on_party_damage(req, _fake_dmg(base_atk * 5), eff)
    assert req.character_states[LID].will_to_win == 1

    # 同队友 0.1s CD 内不重复积攒
    on_party_damage(req, _fake_dmg(base_atk * 15), eff)
    assert req.character_states[LID].will_to_win == 1

    # >= 1000% 基础攻击力 -> +20
    req.character_states[LID].will_cd_actors.clear()
    req.character_states[LID].will_to_win = 0
    on_party_damage(req, _fake_dmg(base_atk * 10), eff)
    assert req.character_states[LID].will_to_win == 20

    # A1: >= 3000% 基础攻击力 -> 20 + 60 = 80
    req.character_states[LID].will_cd_actors.clear()
    req.character_states[LID].will_to_win = 0
    on_party_damage(req, _fake_dmg(base_atk * 30), eff)
    assert req.character_states[LID].will_to_win == 80

    # C1: 积攒 ×5, 上限 300
    party_c1 = _lohen_party(constellation=1, ascension=6, teammates=[('furina', None)])
    req_c1 = ActionRequest(action=lohen.cast_skill(), party=party_c1, character_states={LID: LohenState(stance='qimou')})
    on_party_damage(req_c1, _fake_dmg(base_atk * 30), eff)
    assert req_c1.character_states[LID].will_to_win == 160  # 20*5 + 60


def test_lohen_a4_cryo_reaction_atk_buff():
    from gi_simulator.skills.lohen.mechanics import collect_buffs, on_event
    from gi_simulator.models.actions import ActionEffects

    party = _lohen_party(level=70, ascension=4, teammates=[('furina', None)])
    fid = party[1].character.id
    req = ActionRequest(action=lohen.cast_skill(), party=party, character_states={LID: LohenState(stance='qimou')})

    # ongoing 燃烧不应触发，非冰反应不应触发
    eff = ActionEffects(damages=[])
    on_event(req, ReactionEvent(source_id=fid, reaction='vaporize', elements=['pyro', 'hydro']), eff)
    assert req.character_states[LID].a2_targets == []

    # 冻结（含冰）触发，双方 +15% 攻击力
    on_event(req, ReactionEvent(source_id=fid, reaction='freeze', elements=['cryo', 'hydro']), eff)
    assert req.character_states[LID].a2_targets == [fid]
    assert abs(sum(b.attack_percent for b in collect_buffs(req, 0)) - 0.15) < 1e-6
    assert abs(sum(b.attack_percent for b in collect_buffs(req, 1)) - 0.15) < 1e-6


def test_lohen_c2_c4_c6_explicit():
    # C2 + C4 + C6
    party = _lohen_party(constellation=6, teammates=[('furina', None)])
    # 能量未满时切入奇谋回 15 能量
    req = ActionRequest(
        action=lohen.cast_skill(), party=party,
        character_states={LID: LohenState()},
        equipment_states={LID: EquipmentState(energy=20.0)},
    )
    res_skill = calculate_action(req)
    assert any(e.kind == 'direct_energy' and e.amount == 15.0 for e in res_skill.energy_events)
    req = apply_action_result(req, res_skill)

    # 奇谋中施放爆发：C4 积满争胜 300，C6 不消耗且回满欢悦、暴伤 +175%，C2 获得破邪之刃，延长奇谋 1.65s
    res_burst = calculate_action(req.model_copy(update={'action': lohen.cast_burst()}))
    assert len(res_burst.damages) == 6
    assert any(e.key == 'stance' and e.operation == 'extend' and e.duration == 1.65 for e in res_burst.state_events)
    req = apply_action_result(req, res_burst)
    assert req.character_states[LID].will_to_win == 300
    assert req.character_states[LID].joy == 100
    assert req.character_states[LID].c2_blade_ready is True

    # 下次奇谋普攻触发破邪之刃追击 + 队友精通 +200
    res_na = calculate_action(req.model_copy(update={'action': DEFINITION.action('normal_attack_1')}))
    assert len(res_na.followups) == 1
    assert res_na.followups[0].skill.multiplier == 5.0
    req = apply_action_result(req, res_na)
    assert req.character_states[LID].c2_em_active is True

    # C6 镂骨彻心：可放 5 次，命中延长奇谋 1.25s（7s CD）
    res_etched = calculate_action(req.model_copy(update={'action': lohen.cast_skill_etched()}))
    assert any(e.key == 'stance' and e.operation == 'extend' and e.duration == 1.25 for e in res_etched.state_events)


def test_lohen_battle_simulation_and_icd():
    party = _lohen_party(constellation=2, teammates=[('furina', None)])
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Swap(actor='lohen'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='skill'),  # 自动映射为 skill_etched
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),  # 触发二命破邪之刃
            Wait(frames=1000),  # 等待奇谋到期
        ])],
    ))
    assert battle.completed, battle.error
    assert battle.total_damage > 0
    # 奇谋到期后回到 normal 状态
    assert battle.final_state['characters'][str(LID)]['stance'] == 'normal'
    # 产生了冰元素微粒
    assert any(e.kind == 'particles_spawn' and e.details.get('element') == 'cryo' for e in battle.logs)


def test_lohen_etched_consumes_will_to_win():
    party = _lohen_party(constellation=0, talents=Talents(normal=10, skill=10, burst=10))
    req = ActionRequest(
        action=lohen.cast_skill(), party=party,
        character_states={LID: LohenState(stance='qimou', joy=100, will_to_win=100)},
    )
    # 第一次镂骨彻心：消耗 100 争胜，获得 1 + 100 * 0.004 = 1.4 倍原本伤害
    res1 = calculate_action(req.model_copy(update={'action': lohen.cast_skill_etched()}))
    assert abs(res1.damages[0].breakdown.talent_multiplier - 1.4) < 1e-6
    req = apply_action_result(req, res1)
    assert req.character_states[LID].will_to_win == 0
    assert req.character_states[LID].joy == 0

    # 再次攒满欢悦但没有新积攒争胜，第二次镂骨彻心无争胜加成
    req.character_states[LID].joy = 100
    res2 = calculate_action(req.model_copy(update={'action': lohen.cast_skill_etched()}))
    assert abs(res2.damages[0].breakdown.talent_multiplier - 1.0) < 1e-6
    assert res2.damages[0].expected < res1.damages[0].expected


def test_lohen_qimou_clears_on_switch_and_converts_plunge():
    party = _lohen_party(constellation=0, teammates=[('furina', None)])
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Swap(actor='lohen'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='low_plunge'),
            ActionCommand(action='high_plunge'),
            Wait(frames=60),
            Swap(actor='furina'),  # 退场解除奇谋，清除欢悦与争胜
        ])],
    ))
    assert battle.completed, battle.error
    lohen_state = battle.final_state['characters'][str(LID)]
    assert lohen_state['stance'] == 'normal'
    assert lohen_state['joy'] == 0
    assert lohen_state['will_to_win'] == 0
    # 确认奇谋中的下落攻击也转为冰元素伤害
    plunge_logs = [e for e in battle.logs if e.kind == 'damage' and '坠地冲击' in e.details.get('skill', '')]
    assert len(plunge_logs) == 2
    assert all(e.details.get('element') == 'cryo' for e in plunge_logs)
