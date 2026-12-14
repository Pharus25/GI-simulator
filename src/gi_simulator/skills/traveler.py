"""旅行者七种元素形态共用的部分：普攻、重击、下落的伤害分量与动作（不含任何元素专属规则）。

各元素包的 ``definition.py`` 用 ``BASIC_COMPONENTS`` 展开 combat1 分量，``timings.json`` 写 ``"include": "traveler_timings.json"``
引入同一份帧表，``mechanics.py`` 用 ``basic_attack_damages`` 生成伤害。空与荧的差别由 ``PartyMember.variant`` 决定：帧表的
``variants.aether`` 整条替换对应动作，重击第二段的倍率在这里区分。

空的下落攻击帧 gcsim 没有，沿用荧的。
"""
from gi_simulator.catalog.travelers import AETHER, LUMINE

from .definitions import DamageComponent

NORMAL_COUNT = 5
# 重击第二段：本地数据只有荧的倍率（10 级 142.8%）；空的取自 gcsim（10 级 120.02%），各等级与荧成固定比例。
AETHER_CHARGED_RATIO = .6072 / .7224

BASIC_COMPONENTS = {
    **{f'normal_attack_{i}': DamageComponent('combat1', f'param{i}', 'none', 'attack', 'normal')
       for i in range(1, NORMAL_COUNT + 1)},
    'charged_attack_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'charged_attack_hit_2_aether': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged',
                                                   ratio=AETHER_CHARGED_RATIO),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
}
BASIC_PARAMETERS = {'charged_stamina': ('combat1', 'param8')}
BASIC_ATTACKS = frozenset({*(f'normal_attack_{i}' for i in range(1, NORMAL_COUNT + 1)), 'charged_attack',
                           'plunge_collision', 'low_plunge', 'high_plunge'})


def variant_of(member) -> str:
    """队员选用的版本；未指定时为荧。"""
    return member.variant or LUMINE


def by_variant(member, *, lumine, aether):
    """按空 / 荧取值（如 gcsim 里按 ``c.gender`` 取的命中帧；gender 0 为空、1 为荧）。"""
    return aether if variant_of(member) == AETHER else lumine


def basic_attack_components(key: str, member) -> tuple[str, ...]:
    """普攻、重击、下落动作键对应的伤害分量键。"""
    if key not in BASIC_ATTACKS:
        raise ValueError(f'Not a basic attack of the Traveler: {key}')
    if key == 'charged_attack':
        return ('charged_attack_hit_1',
                by_variant(member, lumine='charged_attack_hit_2', aether='charged_attack_hit_2_aether'))
    return (key,)


def basic_attack_damages(definition, request) -> list:
    """当前动作（``BASIC_ATTACKS`` 之一）的伤害，天赋等级已结算。"""
    level = definition.action_level(request, 'combat1')
    member = request.party[request.caster_index]
    return [definition.damage(component, level, 'final')
            for component in basic_attack_components(request.action.key, member)]
