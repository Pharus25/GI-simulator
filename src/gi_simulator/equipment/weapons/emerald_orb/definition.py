"""翡玉法球：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:emeraldorb'
KEY = 'emeraldorb'
IDENTITY = 14304
PASSIVE_NAME = '激流'

# 上游 r1～r5 values：攻击力提升 20%/25%/30%/35%/40%（百分点）。
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 12
BUFF_FRAMES = BUFF_DURATION * 60
BUFF_KEY = 'emeraldorb.atk'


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
        'condition': '装备者在场时触发蒸发（两种方向）、感电、月感电、冰冻、绽放、月绽放或水元素扩散反应（后台不触发；卡肉不延长）',
        'effect': '12 秒内攻击力提高 20%/25%/30%/35%/40%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.emerald_orb.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '攻击力加成失效',
        'implementation': 'gi_simulator.equipment.weapons.emerald_orb.mechanics:expire_in_place',
    },
)
