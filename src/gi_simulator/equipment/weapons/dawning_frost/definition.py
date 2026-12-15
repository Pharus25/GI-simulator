"""霜辰：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:dawningfrost'
KEY = 'dawningfrost'
IDENTITY = 14434
PASSIVE_NAME = '深宵的胎梦'

BUFF_SECONDS = 10
BUFF_FRAMES = BUFF_SECONDS * 60
CA_KEY = 'dawningfrost.ca'
SKILL_KEY = 'dawningfrost.skill'

# 上游 r1～r5 values 的顺序：重击命中元素精通提升 / 元素战技命中元素精通提升
PARAMETER_SEMANTICS = ('charged_elemental_mastery', 'skill_elemental_mastery')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.ca',
        'name': f'{PASSIVE_NAME}·重击',
        'phase': 'hit / collect_buffs',
        'condition': '装备者在场时，重击命中敌人（不含反应伤害）',
        'effect': '元素精通提升，持续 10 秒，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.dawning_frost.mechanics:on_enemy_hit',
    },
    {
        'id': f'{SOURCE}.skill',
        'name': f'{PASSIVE_NAME}·元素战技',
        'phase': 'hit / collect_buffs',
        'condition': '装备者在场时，元素战技（点按或长按）命中敌人（不含反应伤害）',
        'effect': '元素精通提升，持续 10 秒，再次触发刷新持续时间（与重击效果独立）',
        'implementation': 'gi_simulator.equipment.weapons.dawning_frost.mechanics:on_enemy_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '10 秒持续时间结束',
        'effect': '移除对应的元素精通提升效果',
        'implementation': 'gi_simulator.equipment.weapons.dawning_frost.mechanics:expire_dawning_frost',
    },
)
