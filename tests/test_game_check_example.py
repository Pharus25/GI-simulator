"""Check the supplied aggregate build and the example's comparison conditions."""
import copy

import pytest

from examples.escoffier import (
    make_request, panel, position, prepared_request, damage_rows, healing_rows,
)
from gi_simulator.engine.stats import resolve_combat_stats


def test_exact_aggregate_artifact_contributions_and_build():
    req = make_request()
    member = req.party[0]
    bare = resolve_combat_stats(member.character, weapon=member.weapon).stats
    equipped = panel(req)
    expected = {'hp': 4780, 'attack': 1197, 'defense': 16,
                'crit_rate': .583, 'crit_damage': 1.352, 'energy_recharge': .279}
    for stat, difference in expected.items():
        assert equipped[stat] - bare[stat] == pytest.approx(difference)
    assert member.character.level == 100 and member.constellation == 6
    assert member.weapon.level == 90 and member.weapon.refinement == 5
    assert member.artifacts.sets == {'goldentroupe': 4}
    assert req.enemy.level == 110 and req.enemy.resistance == .1
    assert member.artifacts.pieces[3].main_value == 46.6


def test_comparison_rows_have_correct_states_and_do_not_mutate():
    req = prepared_request(make_request())
    before = copy.deepcopy(req)
    rows = dict(damage_rows(req))
    assert req == before
    assert len(rows) == 11  # Four normal hits, six E/C6 cases, one Q.
    normal = rows['普攻第一段']
    front = rows['战技持续·前台超过2秒']
    recent = rows['战技持续·前台登场2秒内']
    back = rows['战技持续·后台']
    assert normal.breakdown.resistance_multiplier == .9
    assert front.breakdown.resistance_multiplier == pytest.approx(1.225)
    assert front.effective_crit_damage - normal.effective_crit_damage == pytest.approx(.6)
    assert front.breakdown.damage_bonus_multiplier == pytest.approx(1 + .466 + .45)
    assert recent.breakdown.damage_bonus_multiplier == pytest.approx(1 + .466 + .70)
    assert back.breakdown.damage_bonus_multiplier == recent.breakdown.damage_bonus_multiplier
    assert back.non_critical / recent.non_critical == pytest.approx(
        panel(position(req, off_field=True))['attack'] / panel(req)['attack'])
    assert rows['六命追加·后台'].breakdown.skill_multiplier == 5


def test_healing_columns_and_cryo_resonance_do_not_double_count():
    base = make_request()
    no_echo = prepared_request(base)
    echo = prepared_request(base, sweet_echo=True)
    cold_target = prepared_request(make_request(cryo_aura=True))
    before = dict(healing_rows(no_echo))
    after = dict(healing_rows(echo))
    assert before == dict(healing_rows(cold_target))
    assert panel(cold_target)['crit_rate'] == pytest.approx(.825)
    assert before['康复食疗·四命触发'] == pytest.approx(2 * before['康复食疗·四命未触发'])
    assert before['康复食疗·期望'] == pytest.approx(1.825 * before['康复食疗·四命未触发'])
    assert after['爆发初始治疗·每人'] > before['爆发初始治疗·每人']
    assert after['康复食疗·四命未触发'] / before['康复食疗·四命未触发'] == pytest.approx(
        panel(echo)['attack'] / panel(no_echo)['attack'])
