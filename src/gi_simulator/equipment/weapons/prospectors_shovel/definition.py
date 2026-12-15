"""掘金之锹：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:prospectorsshovel'
KEY = 'prospectorsshovel'
IDENTITY = 13433

PASSIVE_NAME = '当机立断'
# 上游 r1～r5 values（百分点）：感电反应伤害提升、月感电反应伤害提升、月兆·满辉额外提升。
PARAMETER_SEMANTICS = ('electro_charged_bonus', 'lunar_charged_bonus', 'ascendant_lunar_charged_bonus')
MOONSIGN_THRESHOLD = 2


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_bonus',
        'name': PASSIVE_NAME,
        'phase': 'party_buffs',
        'condition': '常驻；月兆·满辉（月兆等级 >= 2）时月感电伤害额外提升',
        'effect': '装备者的感电反应伤害提升 48%～96%，月感电（含直接月感电）反应伤害提升 12%～24%，满辉再提升 12%～24%',
        'implementation': 'gi_simulator.equipment.weapons.prospectors_shovel.mechanics:collect_passive_buffs',
    },
)
