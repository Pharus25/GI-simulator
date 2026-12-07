"""赤角石溃杵：精炼参数、防御力加成、普通攻击与重击按防御力追加基础伤害。"""
import pytest

from gi_simulator import ActionRequest, AppliedEffect, Buff, PartyMember, calculate_action, load_character, load_weapon
from gi_simulator.engine.effects import apply_effects
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.aratakiitto import actions as itto

SOURCE = 'weapon:redhornstonethresher'


def request(refinement=1, *, action=None):
    return ActionRequest(
        action=action or itto.cast_normal_attack(1),
        party=[PartyMember(character=load_character('aratakiitto'),
                           weapon=load_weapon('redhornstonethresher', refinement=refinement))],
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 12510
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_defense_and_flat_damage(refinement):
    def_pct = (21 + 7 * refinement) / 100
    ratio = (30 + 10 * refinement) / 100
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.defense_percent for b in buffs if b.name == '赤角石溃杵') == pytest.approx(def_pct)

    defense = resolve_member_stats(r, 0)['defense']
    normal = calculate_action(r)
    usages = [u for u in normal.damages[0].buff_usages if u.name.startswith('赤角石溃杵·')]
    assert len(usages) == 1
    assert usages[0].values['additive_base_damage'] == pytest.approx(defense * ratio)

    charged = calculate_action(request(refinement, action=itto.cast_charged_attack()))
    assert len([u for u in charged.damages[0].buff_usages if u.name.startswith('赤角石溃杵·')]) == 1

    # 元素战技不触发追加基础伤害。
    skill = calculate_action(request(refinement, action=itto.cast_skill()))
    assert [u for u in skill.damages[0].buff_usages if u.name.startswith('赤角石溃杵·')] == []


def test_uses_live_defense_with_buffs_and_ignores_miss():
    base_res = calculate_action(request(1))
    effect = AppliedEffect(effect_id='test.def', source_id=10000057, target='member', target_index=0,
                           buff=Buff(name='防御测试', flat_defense=500))
    buffed_res = calculate_action(apply_effects(request(1), [effect]))
    base_add = next(u.values['additive_base_damage'] for u in base_res.damages[0].buff_usages
                    if u.name.startswith('赤角石溃杵·'))
    buffed_add = next(u.values['additive_base_damage'] for u in buffed_res.damages[0].buff_usages
                      if u.name.startswith('赤角石溃杵·'))
    assert buffed_add - base_add == pytest.approx(500 * 0.40)

    missed = calculate_action(request(1).model_copy(update={'hit': False}))
    assert [u for d in missed.damages for u in d.buff_usages if u.name.startswith('赤角石溃杵·')] == []
