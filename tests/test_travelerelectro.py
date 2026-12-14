"""旅行者（雷）（travelerelectro）技能、丰穰勾玉、突破天赋、命座与按帧战斗测试。"""
import copy
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    EquipmentState,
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
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.traveler_electro import actions as te_actions
from gi_simulator.skills.traveler_electro.definition import CHARACTER_ID, DEFINITION, ENERGY_MAX
from gi_simulator.skills.traveler_electro.models import TravelerElectroInputs, TravelerElectroState


def _traveler(*, cons: int = 0, ascension: int = 6, level: int = 90, variant: str = 'lumine', er_substat: float = 0.0):
    artifacts = (
        artifacts_from_stats(
            main_stats={'sands': 'attack_percent', 'goblet': 'electro_damage_bonus', 'circlet': 'crit_rate'},
            substats={'energy_recharge': er_substat},
        )
        if er_substat
        else None
    )
    return PartyMember(
        character=load_character('travelerelectro', level=level, ascension=ascension),
        constellation=cons,
        variant=variant,
        artifacts=artifacts,
        talents={'normal': 10, 'skill': 10, 'burst': 10},
    )


def _keqing(*, cons: int = 0):
    return PartyMember(
        character=load_character('keqing'),
        constellation=cons,
        talents={'normal': 10, 'skill': 10, 'burst': 10},
    )


def test_upstream_data_and_registration():
    registration = character_registration('travelerelectro')
    resolve(registration.validate_data)(None)
    char = load_character('travelerelectro')
    assert char.id == CHARACTER_ID == 707
    assert ENERGY_MAX == 80


def test_request_immutability():
    party = [_traveler(cons=6), _keqing()]
    req = ActionRequest(
        action=te_actions.cast_skill(hits=3),
        party=party,
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True)},
    )
    snapshot = copy.deepcopy(req.model_dump())
    res = calculate_action(req)
    assert req.model_dump() == snapshot
    assert len(res.damages) == 3


def test_skill_hits_c1_and_c5_level_scaling():
    talent_stats = read_json('stats/talents.json')['travelerelectro']['combat2']
    # C0: 最多 2 枚勾玉，10 级每枚回能 param2[9] = 4.0
    req_c0 = ActionRequest(
        action=te_actions.cast_skill(hits=3),
        party=[_traveler(cons=0), _keqing()],
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=False)},
    )
    res_c0 = calculate_action(req_c0)
    assert len(res_c0.damages) == 3
    assert res_c0.character_states[CHARACTER_ID].amulets == 2

    # C1: 最多 3 枚勾玉
    req_c1 = ActionRequest(
        action=te_actions.cast_skill(hits=3),
        party=[_traveler(cons=1), _keqing()],
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True)},
    )
    res_c1 = calculate_action(req_c1)
    assert res_c1.character_states[CHARACTER_ID].amulets == 0
    assert len(res_c1.energy_events) == 1
    assert res_c1.energy_events[0].amount == pytest.approx(talent_stats['param2'][9] * 3)

    # C5: 战技等级 +3（由 1 级 -> 4 级：3.0 -> 3.5），每枚回能按有效等级结算
    member_lv1_c0 = PartyMember(
        character=load_character('travelerelectro'),
        constellation=0,
        talents={'normal': 1, 'skill': 1, 'burst': 1},
    )
    member_lv1_c5 = PartyMember(
        character=load_character('travelerelectro'),
        constellation=5,
        talents={'normal': 1, 'skill': 1, 'burst': 1},
    )
    res_lv1_c0 = calculate_action(ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[member_lv1_c0],
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True)},
    ))
    res_lv1_c5 = calculate_action(ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[member_lv1_c5],
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True)},
    ))
    assert res_lv1_c0.energy_events[0].amount == pytest.approx(talent_stats['param2'][0])  # 3.0
    assert res_lv1_c5.energy_events[0].amount == pytest.approx(talent_stats['param2'][3])  # 3.5


def test_a4_and_extra_er_statmod():
    # A0（未突破四）：只提供 20% Extra 充能
    req_a0 = ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[_traveler(ascension=3, level=60, er_substat=50.0), _keqing()],
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True, collector_index=1)},
    )
    res_a0 = calculate_action(req_a0)
    er_buff_a0 = res_a0.applied_effects[0].buff
    assert er_buff_a0.extra is True
    assert er_buff_a0.energy_recharge == pytest.approx(0.20)

    # A4（突破四）：旅行者面板 120%（剧情）+ 50%（副词条）= 170% -> 额外 +17%，共 37%
    req_a4 = ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[_traveler(ascension=6, er_substat=50.0), _keqing()],
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True, collector_index=0)},
    )
    res_a4 = calculate_action(req_a4)
    er_buff_a4 = res_a4.applied_effects[0].buff
    assert er_buff_a4.extra is True
    assert er_buff_a4.energy_recharge == pytest.approx(0.20 + 1.70 * 0.10)

    # 应用后旅行者非 Extra 充能仍为 1.70，再次拾取不会把之前的 Extra 37% 计入 A4
    req_after = apply_action_result(req_a4, res_a4)
    assert resolve_member_stats(req_after, 0)['energy_recharge'] == pytest.approx(1.70 + 0.37)
    assert resolve_member_stats(req_after, 0, non_extra=True)['energy_recharge'] == pytest.approx(1.70)

    req_second = req_after.model_copy(update={
        'action': te_actions.cast_skill(hits=1),
        'character_inputs': {CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True, collector_index=1)},
    })
    res_second = calculate_action(req_second)
    assert res_second.applied_effects[0].buff.energy_recharge == pytest.approx(0.20 + 1.70 * 0.10)


def test_c4_energy_threshold():
    keqing = _keqing()
    keqing_id = keqing.character.id  # 40 max energy
    # 能量 13 / 40 = 32.5% < 35% -> 翻倍（4.0 * 2 = 8.0）
    req_low = ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[_traveler(cons=4), keqing],
        equipment_states={keqing_id: EquipmentState(energy=13.0)},
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True, collector_index=1)},
    )
    res_low = calculate_action(req_low)
    assert res_low.energy_events[0].amount == pytest.approx(8.0)

    # 能量 14 / 40 = 35.0% >= 35% -> 不翻倍（4.0）
    req_high = ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[_traveler(cons=4), keqing],
        equipment_states={keqing_id: EquipmentState(energy=14.0)},
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True, collector_index=1)},
    )
    res_high = calculate_action(req_high)
    assert res_high.energy_events[0].amount == pytest.approx(4.0)

    # C3（未解锁四命）低能量也不翻倍
    req_c3 = ActionRequest(
        action=te_actions.cast_skill(hits=1),
        party=[_traveler(cons=3), keqing],
        equipment_states={keqing_id: EquipmentState(energy=0.0)},
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True, collector_index=1)},
    )
    res_c3 = calculate_action(req_c3)
    assert res_c3.energy_events[0].amount == pytest.approx(4.0)


def test_c2_and_c6_falling_thunder():
    party_c2 = [_traveler(cons=2), _keqing()]
    req = ActionRequest(action=te_actions.cast_burst(), party=party_c2)
    req = apply_action_result(req, calculate_action(req))

    # C2: 威光落雷命中施加 8 秒 -15% 雷抗，并恢复 1.0 能量
    req_ft = req.model_copy(update={'action': DEFINITION.action('falling_thunder', 10)})
    res_ft = calculate_action(req_ft)
    assert len(res_ft.applied_effects) == 1
    shred_eff = res_ft.applied_effects[0]
    assert shred_eff.duration == pytest.approx(8.0)
    assert shred_eff.buff.elemental_resistance_shred == {Element.ELECTRO: 0.15}
    assert res_ft.energy_events[0].amount == pytest.approx(1.0)

    # C0: 无减抗
    party_c0 = [_traveler(cons=0), _keqing()]
    req0 = apply_action_result(
        ActionRequest(action=te_actions.cast_burst(), party=party_c0),
        calculate_action(ActionRequest(action=te_actions.cast_burst(), party=party_c0)),
    )
    res0_ft = calculate_action(req0.model_copy(update={'action': DEFINITION.action('falling_thunder', 10)}))
    assert res0_ft.applied_effects == []

    # C6: 每第 3 次威光落雷造成 200% 伤害且额外回 1 点能量
    party_c6 = [_traveler(cons=6), _keqing()]
    req6 = apply_action_result(
        ActionRequest(action=te_actions.cast_burst(), party=party_c6),
        calculate_action(ActionRequest(action=te_actions.cast_burst(), party=party_c6)),
    )
    damages = []
    extra_energies = []
    for _ in range(3):
        res = calculate_action(req6.model_copy(update={'action': DEFINITION.action('falling_thunder', 10)}))
        damages.append(res.damages[0].expected)
        extra_energies.append(sum(e.amount for e in res.energy_events))
        req6 = apply_action_result(req6, res)
    # 第 1 次命中后施加 C2 减抗，故第 2 次伤害高于第 1 次；第 3 次在此基础上 ×2
    assert damages[1] > damages[0]
    assert damages[2] == pytest.approx(damages[1] * 2.0)
    assert extra_energies == [pytest.approx(1.0), pytest.approx(1.0), pytest.approx(2.0)]


def test_battle_a1_cooldown_reduction_and_amulet_delay():
    # 其他角色拾取 2 枚勾玉缩短 3.0 秒冷却；第 107 帧拾取
    keqing = _keqing()
    party = [_traveler(cons=0, ascension=6), keqing]
    battle_other = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[Rotation(steps=[
                Swap(actor='keqing'),
                ActionCommand(action='burst'),
                Swap(actor='travelerelectro'),
                ActionCommand(action='skill[hits=2,amulet_delay=50]'),
                Swap(actor='keqing'),
                Wait(frames=100),
            ])],
        )
    )
    assert battle_other.completed
    # 第 107 帧拾取 2 枚勾玉：+8.0 固定能量与 +32% Extra 充能（20% + A4 12%），加上刻晴自身爆发 A4 +15% 充能，
    # 第 121 帧 2 颗雷微粒在场上到达：2 * 3.0 * (1 + 0.15 + 0.32) = 8.82，合计 16.82
    assert battle_other.final_state['equipment'][str(keqing.character.id)]['energy'] == pytest.approx(16.82)

    # 验证 A1 冷却缩减：战技总冷却 13.5s (810 帧，从第 20 帧起算 -> 第 830 帧就绪)；
    # 刻晴拾取 2 枚缩短 3s (180 帧 -> 第 650 帧就绪)
    battle_recast = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[Rotation(steps=[
                ActionCommand(action='skill[hits=2]'),
                Swap(actor='keqing'),
                Wait(frames=600),
                Swap(actor='travelerelectro'),
                ActionCommand(action='skill'),
            ])],
        )
    )
    assert battle_recast.completed
    skill_casts = [
        e for e in battle_recast.logs
        if e.kind == 'damage' and e.details.get('skill') == '雷影剑 · 技能伤害'
    ]
    assert len(skill_casts) == 3

    # 自己拾取不缩减冷却：同样时间再次施放会等待更久
    battle_self = simulate_battle(
        BattleRequest(
            party=[_traveler(cons=0, ascension=6)],
            damage_mode='expected',
            rotations=[Rotation(steps=[
                ActionCommand(action='skill[hits=2]'),
                Wait(frames=600),
                ActionCommand(action='skill'),
            ])],
        )
    )
    assert not battle_self.completed
    assert 'ready at frame 830' in (battle_self.error or '')


def test_battle_burst_icd_and_expiry_boundaries():
    # 爆发 12s = 720 帧；30 帧限频
    # 分别测试第 719 帧命中（应触发）与第 720 帧命中（已到期，不触发）
    party = [_traveler(cons=0), _keqing()]
    # 旅行者爆发 62 帧 -> 第 62 帧切刻晴（20 帧，第 82 帧）-> wait -> 刻晴 normal_attack_1（命中帧 11）
    # 为精确卡在 719 与 720 帧命中：
    # 0 帧 burst，61 帧切刻晴（第 81 帧就绪）；刻晴 normal_attack_1 命中帧为 +11
    # 若在 708 帧开始 normal_attack_1，命中在 719 帧（爆发内）；709 帧开始则命中在 720 帧（已到期）
    def run_at_wait(wait_frames: int):
        return simulate_battle(
            BattleRequest(
                party=party,
                damage_mode='expected',
                log_mode='full',
                rotations=[Rotation(steps=[
                    ActionCommand(action='burst'),
                    Swap(actor='keqing'),
                    Wait(frames=wait_frames),
                    ActionCommand(action='normal'),
                    Wait(frames=10),
                ])],
            )
        )

    def ft_count(res):
        return sum(1 for e in res.logs if e.kind == 'damage' and e.details.get('skill') == '雷轰电转 · 威光落雷伤害')

    res_in = run_at_wait(709 - 73)
    res_out = run_at_wait(710 - 73)
    assert ft_count(res_in) == 1
    assert ft_count(res_out) == 0

    # 限频边界：刻晴 normal_attack_1 (hit=11) + normal_attack_2 (duration=21, hit=11 -> +21 帧命中，总间隔 <30)
    # 只应触发 1 次威光落雷；再接 normal_attack_3 (hit=13) 间隔 >=30 则触发第 2 次
    res_icd = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[Rotation(steps=[
                ActionCommand(action='burst'),
                Swap(actor='keqing'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                Wait(frames=10),
            ])],
        )
    )
    assert ft_count(res_icd) == 2


def test_lumine_vs_aether_variants():
    def run_variant(variant: str):
        return simulate_battle(
            BattleRequest(
                party=[_traveler(variant=variant)],
                damage_mode='expected',
                rotations=[Rotation(steps=[
                    ActionCommand(action='skill'),
                    ActionCommand(action='burst'),
                    ActionCommand(action='normal'),
                    ActionCommand(action='charged_attack'),
                ])],
            )
        )

    lumine = run_variant('lumine')
    aether = run_variant('aether')
    assert lumine.completed and aether.completed
    # 空的重击第二段倍率与动作帧均与荧不同
    assert lumine.duration_frames != aether.duration_frames
    assert lumine.total_damage != pytest.approx(aether.total_damage)
