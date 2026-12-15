"""天光的纺琴：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:etherlightspindlelute'
KEY = 'etherlightspindlelute'
IDENTITY = 14432
PASSIVE_NAME = '最后的歌者'

BUFF_SECONDS = 20
BUFF_FRAMES = BUFF_SECONDS * 60
BUFF_KEY = 'etherlightspindlelute.em'

# 上游 r1～r5 values 的顺序：元素精通提升
PARAMETER_SEMANTICS = ('elemental_mastery',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.em',
        'name': PASSIVE_NAME,
        'phase': 'cast / collect_buffs',
        'condition': '装备者在场施放元素战技',
        'effect': '元素精通提升，持续 20 秒，再次施放刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.etherlight_spindle_lute.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '20 秒持续时间结束',
        'effect': '移除元素精通提升效果',
        'implementation': 'gi_simulator.equipment.weapons.etherlight_spindle_lute.mechanics:expire_etherlight_spindle_lute',
    },
)
