"""万能钥匙：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:masterkey'
KEY = 'masterkey'
IDENTITY = 12433
PASSIVE_NAME = '迎刃而解'

# 上游 r1～r5 values：元素精通提升 60～120 点；月兆·满辉额外提升 60～120 点。
PARAMETER_SEMANTICS = ('elemental_mastery', 'ascendant_elemental_mastery')
BUFF_DURATION = 12
BUFF_KEY = 'masterkey.buff'
MOONSIGN_THRESHOLD = 2


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
        'moonsign_threshold': MOONSIGN_THRESHOLD,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction',
        'name': PASSIVE_NAME,
        'phase': 'on_event / party_buffs',
        'condition': '装备者在敌人身上触发任意元素反应（含碎冰、月反应、星烁反应；排除超绽放/烈绽放与持续燃烧跳伤；后台也可触发）',
        'effect': '12 秒内元素精通提升 60/75/90/105/120 点；月兆·满辉（月兆等级 ≥ 2）时额外提升 60/75/90/105/120 点，重复触发刷新',
        'implementation': 'gi_simulator.equipment.weapons.master_key.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '元素精通加成失效',
        'implementation': 'gi_simulator.equipment.weapons.master_key.mechanics:expire_in_place',
    },
)
