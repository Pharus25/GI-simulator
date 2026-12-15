"""乌髓孑灯：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:blackmarrowlantern'
KEY = 'blackmarrowlantern'
IDENTITY = 14433
PASSIVE_NAME = '结契的凭证'

# 上游 r1～r5 values：r1 为 48%（绽放增伤，百分点）、12%（月绽放增伤，百分点）、12%（月兆·满辉额外月绽放增伤，百分点）。
PARAMETER_SEMANTICS = ('bloom_bonus', 'lunar_bloom_bonus', 'ascendant_gleam_lunar_bloom_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.bloom',
        'name': f'{PASSIVE_NAME}·绽放',
        'phase': 'collect',
        'condition': '装备者触发绽放反应（不含超绽放、烈绽放）',
        'effect': '绽放反应造成的伤害提升 48%/60%/72%/84%/96%',
        'implementation': 'gi_simulator.equipment.weapons.blackmarrow_lantern.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.lunar_bloom',
        'name': f'{PASSIVE_NAME}·月绽放',
        'phase': 'collect',
        'condition': '装备者造成直接月绽放伤害（月兆·满辉时额外提升）',
        'effect': '月绽放伤害提升 12%～24%；月兆·满辉时额外提升 12%～24%',
        'implementation': 'gi_simulator.equipment.weapons.blackmarrow_lantern.mechanics:collect_passive_buffs',
    },
)
