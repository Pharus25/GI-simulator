"""甲级宝珏：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:twinnephrite'
KEY = 'twinnephrite'
IDENTITY = 14305
PASSIVE_NAME = '奔袭战术'

# 上游 r1～r5 values（百分点）：r1 为 12%（攻击力提升，同时移动速度提升不模拟）。
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 15
BUFF_FRAMES = BUFF_DURATION * 60
BUFF_KEY = 'twinnephrite.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.atk',
        'name': PASSIVE_NAME,
        'phase': 'hit / collect',
        'condition': '装备者本人在场命中且击败敌人（显式输入 enemy_defeated=True，用后消费；'
                     '按帧战斗单目标模型不会自动触发；移动速度不模拟；卡肉不延长）',
        'effect': '15 秒内攻击力提升 12%/14%/16%/18%/20%，重复触发刷新持续时间（不叠层）',
        'implementation': 'gi_simulator.equipment.weapons.twin_nephrite.mechanics:trigger_defeat_atk',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '15 秒持续时间结束',
        'effect': '攻击力加成失效',
        'implementation': 'gi_simulator.equipment.weapons.twin_nephrite.mechanics:expire_twin_nephrite',
    },
)
