"""宗室系列武器：身份、参数语义与机制索引。"""
SOURCE = 'weapon:royallongsword'
KEY = 'royallongsword'
IDENTITY = 11404

# 上游 r1～r5 values：r1 为 8%（每层暴击率提升，百分点）。
PARAMETER_SEMANTICS = ('crit_rate_per_stack',)
INTERVAL = 0.3
MAX_STACKS = 5


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=None):
    """同效果的宗室系列武器（宗室长剑、宗室大剑、宗室长枪、宗室猎弓、宗室秘法录）各自的机制索引。"""
    label = f'{name}·专注' if name else '专注'
    return (
        {
            'id': f'weapon:{key}.stacks',
            'name': label,
            'phase': 'on_hit / on_reaction_damage / collect',
            'condition': '装备者造成非零伤害（含后台与剧变反应）；未暴击时每 0.3 秒至多叠 1 层，暴击时立即清空（不受限频限制也不启动限频）',
            'effect': '未暴击叠加一层暴击率（至多 5 层，无持续时间）；暴击后移除全部层数',
            'implementation': 'gi_simulator.equipment.weapons.royal.mechanics:handle_hit',
        },
        {
            'id': f'weapon:{key}.expiry',
            'name': '限频结束',
            'phase': 'expiry',
            'condition': '0.3 秒限频结束',
            'effect': '恢复可叠层状态',
            'implementation': 'gi_simulator.equipment.weapons.royal.mechanics:expire_in_place',
        },
    )


MECHANISMS = mechanisms_for(KEY, '宗室长剑')
GREATSWORD_MECHANISMS = mechanisms_for('royalgreatsword', '宗室大剑')
SPEAR_MECHANISMS = mechanisms_for('royalspear', '宗室猎枪')
BOW_MECHANISMS = mechanisms_for('royalbow', '宗室长弓')
CATALYST_MECHANISMS = mechanisms_for('royalgrimoire', '宗室秘法录')
