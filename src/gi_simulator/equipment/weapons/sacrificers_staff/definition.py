"""圣祭者的辉杖：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:sacrificersstaff'
KEY = 'sacrificersstaff'
IDENTITY = 13434

PASSIVE_NAME = '未染的觖望'
# 上游 r1～r5 values（百分点）：每层攻击力提升、元素充能效率提升。
PARAMETER_SEMANTICS = ('attack_percent', 'energy_recharge')
MAX_STACKS = 3
# 本地描述为 6 秒；gcsim sacrificersstaff.go 写为 300 帧（5 秒），此处按本地描述实现。
BUFF_DURATION = 6
BUFF_KEY = 'sacrificersstaff.buff'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_IMPL = 'gi_simulator.equipment.weapons.sacrificers_staff.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_hit',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '装备者的元素战技命中敌人（后台也可触发，无限频；触发本次命中不吃新叠层）',
        'effect': '获得 1 层「未染的觖望」，至多 3 层，持续 6 秒（刷新整体持续时间）；每层攻击力与元素充能效率按精炼提升',
        'implementation': f'{_IMPL}:on_skill_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果到期',
        'phase': 'expiry',
        'condition': '6 秒持续时间结束',
        'effect': '清空层数',
        'implementation': f'{_IMPL}:expire_sacrificers_staff',
    },
)
