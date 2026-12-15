"""黑岩系列武器：身份、参数语义与机制索引。"""
SOURCE = 'weapon:blackclifflongsword'
KEY = 'blackclifflongsword'
IDENTITY = 11408
PASSIVE_NAME = '乘胜追击'

# 上游 r1～r5 values（百分点）：r1 为 12%。
PARAMETER_SEMANTICS = ('attack_percent',)

MAX_STACKS = 3
STACK_DURATION = 30
STACK_KEY_PREFIX = 'blackcliff.stack.'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=PASSIVE_NAME):
    """同效果的黑岩系列武器各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.attack',
            'name': name,
            'phase': 'hit',
            'condition': '装备者本人在场命中且击败敌人（显式输入 enemy_defeated=True，用后消费；'
                         '按帧战斗单目标模型不会自动触发）',
            'effect': '攻击力按精炼提升，至多 3 层，每层独立持续 30 秒，满 3 层时覆盖最早一层',
            'implementation': 'gi_simulator.equipment.weapons.blackcliff.mechanics:trigger_defeat_stack',
        },
        {
            'id': f'weapon:{key}.expiry',
            'name': '层数到期',
            'phase': 'expiry',
            'condition': '单层 30 秒持续时间结束',
            'effect': '对应层数失效',
            'implementation': 'gi_simulator.equipment.weapons.blackcliff.mechanics:expire_blackcliff',
        },
    )


MECHANISMS = mechanisms_for(KEY, PASSIVE_NAME)
SLASHER_MECHANISMS = mechanisms_for('blackcliffslasher', PASSIVE_NAME)
POLE_MECHANISMS = mechanisms_for('blackcliffpole', PASSIVE_NAME)
WARBOW_MECHANISMS = mechanisms_for('blackcliffwarbow', PASSIVE_NAME)
CATALYST_MECHANISMS = mechanisms_for('blackcliffagate', PASSIVE_NAME)
