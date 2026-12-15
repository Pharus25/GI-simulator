"""铁影阔剑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:ferrousshadow'
KEY = 'ferrousshadow'
IDENTITY = 12301
PASSIVE_NAME = '不屈'

# 上游 r1～r5 values：r1 为 70%（生命值阈值，百分点）、30%（重击伤害提升，百分点）。
# 与 gcsim 的边界差异：本地描述为「生命值低于 {0}」，按 ratio < 阈值判断；gcsim 为 ratio <= hpCheck。
# 「重击不会轻易被打断」（抗打断）与伤害无关，不模拟。
PARAMETER_SEMANTICS = ('hp_threshold', 'charged_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.charged_damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'snapshot': 'live',
        'condition': '装备者重击命中时，当前生命值比例低于 70%/75%/80%/85%/90%（不限在场；抗打断不模拟）',
        'effect': '重击伤害提高 30%/35%/40%/45%/50%',
        'implementation': 'gi_simulator.equipment.weapons.ferrous_shadow.mechanics:hit_charged_damage_bonus',
    },
)
