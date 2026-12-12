"""character kirara: acceptance tests."""
import pytest

from enka.enums.gi import Element
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, Rotation, Wait,
    apply_action_result, calculate_action, load_character, simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import PartyMember
from gi_simulator.skills.kirara.actions import (
    cast_burst, cast_skill, cast_skill_hold, normal_attack_1, skill_kick,
)
from gi_simulator.skills.kirara.definition import CHARACTER_ID, DEFINITION
from gi_simulator.skills.kirara.models import KiraraInputs, KiraraState


def test_registration_and_upstream_data():
    registration = character_registration('kirara')
    resolve(registration.validate_data)(None)


def test_basic_attacks_and_skill_burst_explicit():
    kirara = load_character('kirara', level=90, ascension=6)
    member = PartyMember(character=kirara, constellation=0)

    # 普攻三段为两击
    n3 = calculate_action(ActionRequest(
        party=[member], caster_index=0, action=DEFINITION.action('normal_attack_3'),
    ))
    assert len(n3.damages) == 2

    # 重击为三击
    ca = calculate_action(ActionRequest(
        party=[member], caster_index=0, action=DEFINITION.action('charged_attack'),
    ))
    assert len(ca.damages) == 3

    # 下落
    for key in ('plunge_collision', 'low_plunge', 'high_plunge'):
        res = calculate_action(ActionRequest(
            party=[member], caster_index=0, action=DEFINITION.action(key),
        ))
        assert len(res.damages) == 1

    # 显式单段与非法动作
    assert skill_kick().element == Element.DENDRO
    assert normal_attack_1().damage_type == 'normal'
    with pytest.raises(ValueError, match='Unsupported kirara action'):
        calculate_action(ActionRequest(
            party=[member], caster_index=0, action=DEFINITION.action('unknown_action'),
        ))


def test_a4_live_max_hp_scaling_and_constellations():
    kirara_a3 = load_character('kirara', level=60, ascension=3)
    kirara_a4 = load_character('kirara', level=60, ascension=4)
    kirara_a6 = load_character('kirara', level=90, ascension=6)

    # A4：突破四提升战技与爆发伤害（与 A3 对比）
    res_a3 = calculate_action(ActionRequest(
        party=[PartyMember(character=kirara_a3, constellation=0)],
        caster_index=0,
        action=cast_skill(),
    ))
    res_a4 = calculate_action(ActionRequest(
        party=[PartyMember(character=kirara_a4, constellation=0)],
        caster_index=0,
        action=cast_skill(),
    ))
    assert res_a4.damages[0].expected > res_a3.damages[0].expected

    # C1：爆发时根据 MaxHP 额外生成猫草豆蔻（至少 1 枚，至多 4 枚）
    res_c1 = calculate_action(ActionRequest(
        party=[PartyMember(character=kirara_a6, constellation=1)],
        caster_index=0,
        action=cast_burst(),
    ))
    state_c1 = res_c1.character_states[CHARACTER_ID]
    assert isinstance(state_c1, KiraraState)
    assert state_c1.cardamoms >= 7  # 90级突破6生命 > 8000 -> 6 + 1 = 7

    # C2 显式输入：为队友施加要件护盾；C6：全队元素伤害加成
    teammate = load_character('yelan', level=90, ascension=6)
    req_c2_c6 = ActionRequest(
        party=[
            PartyMember(character=kirara_a6, constellation=6),
            PartyMember(character=teammate, constellation=0),
        ],
        caster_index=0,
        action=cast_skill_hold(hold=60),
        character_inputs={
            CHARACTER_ID: KiraraInputs(a1_stacks=2, c2_target_indices=(0, 1)),
        },
    )
    res_c2_c6 = calculate_action(req_c2_c6)
    assert len(res_c2_c6.damages) == 3  # 2 次冲撞 + 1 次翻正爪击
    next_req = apply_action_result(req_c2_c6, res_c2_c6)
    assert CHARACTER_ID not in next_req.character_inputs


def test_battle_shields_stacking_a1_burst_and_c4_c6():
    # 点按 + 长按叠加护盾（含上限截断）、A1 叠层、爆发豆蔻、C4 协同与 C6 增伤
    req_c0 = BattleRequest(
        party=[{'character': 'kirara', 'constellation': 0}],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='wait_frames' if False else 'normal'),
            Wait(frames=480),
            ActionCommand(action='skill[hold=90]'),
            ActionCommand(action='burst[hits=3,mine_delay=100]'),
            Wait(frames=800),
        ])],
    )
    res_c0 = simulate_battle(req_c0)
    assert res_c0.completed
    shields = [e.details['absorption'] for e in res_c0.logs if e.kind == 'shield']
    # 点按 1 面 + 长按初始叠加 1 面（已达上限）+ 长按结束 A1 叠加 1 面（保持上限）= 3 面
    assert len(shields) == 3
    assert shields[1] > shields[0]
    assert shields[2] == pytest.approx(shields[1])

    # C6 下：C1 额外豆蔻 + C4 协同攻击 + C6 增伤
    req_c6 = BattleRequest(
        party=[{'character': 'kirara', 'constellation': 6}],
        damage_mode='expected',
        rotations=req_c0.rotations,
    )
    res_c6 = simulate_battle(req_c6)
    assert res_c6.completed
    assert res_c6.total_damage > res_c0.total_damage
    attack_names = {e.details.get('skill') for e in res_c6.logs if e.kind == 'damage'}
    assert '猫草小豆蔻' in attack_names
