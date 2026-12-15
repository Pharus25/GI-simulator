"""暗铁剑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:darkironsword'
KEY = 'darkironsword'
IDENTITY = 11304
PASSIVE_NAME = '过载'

# 上游 r1～r5 values：攻击力提升 20%～40%（百分点）。
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 12
BUFF_FRAMES = BUFF_DURATION * 60
BUFF_KEY = 'darkironsword.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.atk',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者在场时触发超载、超导、星超导、感电、月感电、原激化、超激化、超绽放或雷元素扩散反应（后台不触发；卡肉不延长）',
        'effect': '12 秒内攻击力提高 20%/25%/30%/35%/40%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.dark_iron_sword.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '攻击力加成失效',
        'implementation': 'gi_simulator.equipment.weapons.dark_iron_sword.mechanics:expire_in_place',
    },
)
