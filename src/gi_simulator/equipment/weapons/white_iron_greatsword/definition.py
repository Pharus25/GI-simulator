"""白铁大剑与反曲弓：身份、参数语义与机制索引。"""
SOURCE = 'weapon:whiteirongreatsword'
KEY = 'whiteirongreatsword'
IDENTITY = 12303
PASSIVE_NAME = '收割'

# 上游 r1～r5 values（百分点）：r1 为 8%（按生命值上限回复的比例）。
PARAMETER_SEMANTICS = ('healing_from_max_hp',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=PASSIVE_NAME):
    """同效果的白铁大剑与反曲弓各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.heal',
            'name': name,
            'phase': 'hit',
            'condition': '装备者本人在场命中且击败敌人（显式输入 enemy_defeated=True，用后消费；'
                         '按帧战斗单目标模型不会自动触发）',
            'effect': '按装备者生命值上限的 8%/10%/12%/14%/16% 恢复装备者自身生命值',
            'implementation': 'gi_simulator.equipment.weapons.white_iron_greatsword.mechanics:trigger_defeat_heal',
        },
    )


MECHANISMS = mechanisms_for(KEY, PASSIVE_NAME)
RECURVE_MECHANISMS = mechanisms_for('recurvebow', PASSIVE_NAME)
