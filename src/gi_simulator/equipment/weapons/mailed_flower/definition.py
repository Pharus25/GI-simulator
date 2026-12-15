"""饰铁之花：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:mailedflower'
KEY = 'mailedflower'
IDENTITY = 12418
PASSIVE_NAME = '风与花的密语'

# 上游 r1～r5 values：攻击力提升 12%～24%（百分点），元素精通提升 48～96 点。
PARAMETER_SEMANTICS = ('attack_percent', 'elemental_mastery')

BUFF_DURATION = 8
BUFF_KEY = 'mailedflower.buff'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': 'weapon:mailedflower.buff',
        'name': PASSIVE_NAME,
        'phase': 'hit / on_event / collect',
        'condition': '装备者在前台以元素战技命中敌人，或装备者在前台触发任意元素反应（含碎冰，不含持续燃烧跳伤；本地描述未写前台限制，按 gcsim 实现）',
        'effect': '攻击力提升 12%/15%/18%/21%/24%、元素精通提升 48/60/72/84/96 点，持续 8 秒，重复触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.mailed_flower.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:mailedflower.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '8 秒持续时间结束',
        'effect': '攻击力与元素精通加成失效',
        'implementation': 'gi_simulator.equipment.weapons.mailed_flower.mechanics:expire_in_place',
    },
)
