"""character shikanoinheizou: acceptance tests."""
import pytest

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
from gi_simulator.catalog.characters import SHIKANOINHEIZOU
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects, HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.shikanoinheizou import actions as heizou
from gi_simulator.skills.shikanoinheizou.definition import DEFINITION
from gi_simulator.skills.shikanoinheizou.mechanics import apply_swirl_a1
from gi_simulator.skills.shikanoinheizou.models import (
    ShikanoinheizouHitInputs,
    ShikanoinheizouInputs,
    ShikanoinheizouState,
)


def _make_party(*, cons: int = 0, ascension: int = 6):
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'crit_rate': 20, 'crit_damage': 40},
        sets={},
    )
    char = load_character('shikanoinheizou').model_copy(update={'ascension': ascension})
    return [
        PartyMember(character=char, constellation=cons, artifacts=artifacts),
        PartyMember(character=load_character('xingqiu'), constellation=6),
    ]


def test_registration_and_upstream_data():
    registration = character_registration('shikanoinheizou')
    resolve(registration.validate_data)(None)
    assert registration.character_id == SHIKANOINHEIZOU.character_id == 10000059
    assert registration.energy_max == 40


def test_declension_multiplier_and_a4_mastery():
    party = _make_party(cons=0)
    req0 = ActionRequest(action=heizou.cast_skill(), party=party)
    res0 = calculate_action(req0)

    req4 = ActionRequest(action=heizou.cast_skill(), party=party)
    req4.character_inputs[SHIKANOINHEIZOU.character_id] = ShikanoinheizouInputs(declension_stacks=4)
    res4 = calculate_action(req4)

    base = DEFINITION.parameter('combat2', 'param1', 10)
    dec = DEFINITION.named_parameter('declension_bonus', 10)
    conv = DEFINITION.named_parameter('conviction_bonus', 10)
    expected_ratio = (base + 4 * dec + conv) / base
    assert res4.damages[0].expected == pytest.approx(res0.damages[0].expected * expected_ratio, rel=1e-6)

    # A4: 勠心拳命中后，除平藏外其他队员精通 +80
    after = apply_action_result(req4, res4)
    heizou_em = resolve_member_stats(after, 0)['elemental_mastery']
    xingqiu_em = resolve_member_stats(after, 1)['elemental_mastery']
    assert heizou_em == pytest.approx(0.0)
    assert xingqiu_em == pytest.approx(80.0)


def test_c6_crit_rate_and_conviction_crit_damage():
    # 对比 3 命与 6 命（两者战技等级同为 13 级），单独验证 C6 暴击率 +16% 与正论暴击伤害 +32%
    party3 = _make_party(cons=3)
    party6 = _make_party(cons=6)

    req3 = ActionRequest(action=heizou.cast_skill(), party=party3)
    req3.character_inputs[SHIKANOINHEIZOU.character_id] = ShikanoinheizouInputs(declension_stacks=4)
    res3 = calculate_action(req3)

    req6 = ActionRequest(action=heizou.cast_skill(), party=party6)
    req6.character_inputs[SHIKANOINHEIZOU.character_id] = ShikanoinheizouInputs(declension_stacks=4)
    res6 = calculate_action(req6)

    # 3 命：base CR=25%, CD=50%+62.2%+40%=152.2% -> avg = 1 + 0.25 * 1.522 = 1.3805
    # 6 命：CR=41%, CD=184.2% -> avg = 1 + 0.41 * 1.842 = 1.75522
    assert res6.damages[0].expected / res3.damages[0].expected == pytest.approx(1.75522 / 1.3805, rel=1e-6)


def test_a1_swirl_grants_declension_and_c4_iris_energy():
    party = _make_party(cons=4)
    req = ActionRequest(action=heizou.cast_burst(), party=party)
    req.character_states[SHIKANOINHEIZOU.character_id] = ShikanoinheizouState()
    effects = ActionEffects()
    swirl_evt = ReactionEvent(
        source_id=SHIKANOINHEIZOU.character_id,
        reaction=Reaction.SWIRL,
        elements=[Element.ANEMO, Element.HYDRO],
    )
    assert apply_swirl_a1(req, swirl_evt, effects)
    assert req.character_states[SHIKANOINHEIZOU.character_id].declension_stacks == 1

    # 聚风蹴命中带水附着敌人 -> 生成聚风真眼；聚风真眼命中 -> 4 命回能 9 点
    req.hit_contexts = [HitContext(character_inputs={SHIKANOINHEIZOU.character_id: ShikanoinheizouHitInputs(iris_element='hydro')})]
    res = calculate_action(req)
    assert len(res.followups) == 1
    assert res.followups[0].skill.element.name == 'HYDRO'

    # 显式校验聚风真眼命中触发 C4 回能
    iris_req = apply_action_result(req, res)
    iris_req.action = heizou.DEFINITION.action('windmuster_iris', 10, 'base')
    iris_res = calculate_action(iris_req)
    assert any(e.amount == pytest.approx(9.0) for e in iris_res.energy_events)


def test_battle_hold_charge_c1_and_iris():
    # 按帧战斗：行秋 E 挂水 -> 切平藏（1 命 +1 层变格 & +15% 攻速）-> Q（触发聚风真眼与 4 命回能）-> 长按 E 蓄满 4 层
    result = simulate_battle(
        BattleRequest(
            party=_make_party(cons=6),
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='xingqiu'),
                        ActionCommand(action='skill'),
                        Swap(actor='shikanoinheizou'),
                        ActionCommand(action='burst'),
                        ActionCommand(action='skill_hold'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='charged_attack'),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    assert result.completed, result.error
    assert '聚风蹴 · 聚风真眼伤害' in result.damage_by_skill
    assert '勠心拳 · 技能伤害' in result.damage_by_skill


def test_declension_expires_after_60_seconds():
    # 验证变格 60 秒（3600 帧）自然到期清零
    result = simulate_battle(
        BattleRequest(
            party=_make_party(cons=1),
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='xingqiu'),
                        Swap(actor='shikanoinheizou'),  # 1 命获得 1 层变格
                        Wait(frames=3601),
                    ]
                )
            ],
        )
    )
    assert result.completed, result.error
    state = ShikanoinheizouState.model_validate(
        result.final_state['characters'][str(SHIKANOINHEIZOU.character_id)]
    )
    assert state.declension_stacks == 0


@pytest.mark.parametrize('wait, iris', [(100, True), (520, False)])
def test_battle_iris_checks_aura_after_the_slugger_swirls(wait, iris):
    """gcsim：聚风真眼的附着检查在真空弹扩散之后；附着被扩散耗尽时不生成真眼（班尼特战技 2U 火，久等后只剩不足 0.5U）。"""
    party = [_make_party()[0], PartyMember(character=load_character('bennett'))]
    result = simulate_battle(BattleRequest(party=party, log_mode='full', rotations=[Rotation(steps=[
        Swap(actor='bennett'), ActionCommand(action='skill'), Wait(frames=wait),
        Swap(actor='shikanoinheizou'), ActionCommand(action='burst'), Wait(frames=60)])]))
    assert result.completed, result.error
    assert ('聚风蹴 · 聚风真眼伤害' in result.damage_by_skill) is iris


def test_battle_skill_swirl_keeps_the_a1_stack_after_consuming_declension():
    """gcsim：突破一监听扩散伤害（反应后 1 帧），勠心拳命中回调先清零变格，扩散伤害随后给的 1 层保留下来。"""
    party = [_make_party()[0], PartyMember(character=load_character('bennett'))]
    result = simulate_battle(BattleRequest(party=party, log_mode='full', rotations=[Rotation(steps=[
        Swap(actor='bennett'), ActionCommand(action='skill'), Wait(frames=60),
        Swap(actor='shikanoinheizou'), ActionCommand(action='skill'), Wait(frames=60)])]))
    assert result.completed, result.error
    hit = next(e.frame for e in result.logs if e.kind == 'damage' and e.details['skill'] == '勠心拳 · 技能伤害')
    swirl = next(e.frame for e in result.logs if e.kind == 'reaction' and e.details['reaction'] == 'swirl')
    assert swirl == hit
    changes = [(e.frame, e.details['after']['declension_stacks']) for e in result.logs
               if e.kind == 'state_change' and 'declension_stacks' in e.details.get('after', {})]
    assert changes[-1] == (hit + 1, 1)
