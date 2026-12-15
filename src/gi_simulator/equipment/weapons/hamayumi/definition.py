"""破魔之弓：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:hamayumi'
KEY = 'hamayumi'
IDENTITY = 15414

PASSIVE_NAME = '浅濑之弭'
# 上游 r1～r5 values：r1 为 16%（普通攻击伤害提升，百分点）、12%（重击伤害提升，百分点）。
PARAMETER_SEMANTICS = ('normal_damage_bonus', 'charged_damage_bonus')


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'full_energy_multiplier': 2,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '常驻生效；装备者当前元素能量等于元素能量上限时效果翻倍（命中时实时读取）',
        'effect': '普通攻击伤害提升 16%/20%/24%/28%/32%（满能量 32%/40%/48%/56%/64%），重击伤害提升 12%/15%/18%/21%/24%（满能量 24%/30%/36%/42%/48%）',
        'implementation': 'gi_simulator.equipment.weapons.hamayumi.mechanics:collect_passive_buffs',
    },
)
