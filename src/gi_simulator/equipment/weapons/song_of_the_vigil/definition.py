"""戍望谣歌：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:songofthevigil'
KEY = 'songofthevigil'
IDENTITY = 13436

PASSIVE_NAME = '旧日和弦'
# 上游 r1～r5 values：r1 为 4（恢复元素能量）、20%（触发星烁反应后攻击力提升，百分点）。
PARAMETER_SEMANTICS = ('energy_restore', 'attack_percent')
ICD_SECONDS = 9
BUFF_DURATION = 12
ICD_KEY = 'songofthevigil.icd'
ATK_KEY = 'songofthevigil.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'cooldown': ICD_SECONDS,
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_energy',
        'name': PASSIVE_NAME,
        'phase': 'on_event',
        'condition': '装备者触发任意元素反应（不含持续燃烧跳伤；后台也可触发），9 秒一次',
        'effect': '为装备者恢复 4/5/6/7/8 点元素能量',
        'implementation': 'gi_simulator.equipment.weapons.song_of_the_vigil.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.stellar_atk',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者触发星烁反应（星超导、星扩散；不含直接星烁伤害；后台也可触发）',
        'effect': '12 秒内装备者攻击力提升 20%/25%/30%/35%/40%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.song_of_the_vigil.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '9 秒回能限频结束，或 12 秒攻击力加成结束',
        'effect': '恢复回能可触发状态或移除攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.song_of_the_vigil.mechanics:expire_in_place',
    },
)
