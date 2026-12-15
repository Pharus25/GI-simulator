"""飞天御剑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:skyridersword'
KEY = 'skyridersword'
IDENTITY = 11306
PASSIVE_NAME = '决心'

# 上游 r1～r5 values：攻击力提升 12%～24%（百分点）。移动速度提升不模拟。
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 15
BUFF_FRAMES = BUFF_DURATION * 60
BUFF_KEY = 'skyridersword.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.atk',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / collect',
        'condition': '装备者在场施放元素爆发时触发（重复施放刷新；卡肉不延长；移动速度提升不模拟）',
        'effect': '15 秒内攻击力提高 12%/15%/18%/21%/24%',
        'implementation': 'gi_simulator.equipment.weapons.skyrider_sword.mechanics:on_burst_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '15 秒持续时间结束',
        'effect': '攻击力加成失效',
        'implementation': 'gi_simulator.equipment.weapons.skyrider_sword.mechanics:expire_in_place',
    },
)
