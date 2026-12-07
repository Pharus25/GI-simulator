"""gcsim 的 Extra 属性（``Buff.extra``）：面板属性换算与 ``non_extra`` 读取不计入，伤害加成换算计入。"""
import pytest

from gi_simulator import Buff, load_character
from gi_simulator.engine.stats import resolve_combat_stats
from gi_simulator.models.buffs import StatConversion


def resolve(*buffs, non_extra=False):
    return resolve_combat_stats(load_character('cyno'), list(buffs), non_extra=non_extra)


def converted(result, name):
    return next(b for b in result.buffs if b.name == name)


PLAIN = Buff(name='精通', elemental_mastery=100)
EXTRA = Buff(name='纳西妲突破一', elemental_mastery=200, extra=True)
TO_ATTACK = Buff(name='精通转攻击', conversions=[StatConversion(source='elemental_mastery', target='flat_attack', ratio=.5)])
TO_DAMAGE = Buff(name='精通转增伤', conversions=[StatConversion(source='elemental_mastery', target='damage_bonus', ratio=.001)])


def test_panel_conversion_ignores_extra_buffs():
    base = resolve(PLAIN, TO_ATTACK)
    with_extra = resolve(PLAIN, EXTRA, TO_ATTACK)
    assert converted(with_extra, '精通转攻击').flat_attack == pytest.approx(converted(base, '精通转攻击').flat_attack)
    # Extra 增益本身仍计入面板。
    assert with_extra.stats['elemental_mastery'] == pytest.approx(base.stats['elemental_mastery'] + 200)


def test_damage_bonus_conversion_reads_extra_buffs():
    base = converted(resolve(PLAIN, TO_DAMAGE), '精通转增伤').damage_bonus
    with_extra = converted(resolve(PLAIN, EXTRA, TO_DAMAGE), '精通转增伤').damage_bonus
    assert with_extra - base == pytest.approx(200 * .001)


def test_non_extra_panel_drops_extra_buffs_and_conversions():
    full = resolve(PLAIN, EXTRA, TO_ATTACK)
    plain = resolve(PLAIN, EXTRA, TO_ATTACK, non_extra=True)
    assert plain.stats['elemental_mastery'] == pytest.approx(full.stats['elemental_mastery'] - 200)
    assert plain.stats['attack'] == pytest.approx(resolve(PLAIN).stats['attack'])
