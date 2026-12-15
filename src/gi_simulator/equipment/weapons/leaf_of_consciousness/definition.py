"""原木刀 / 森林王器共用定义：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:sapwoodblade'
KEY = 'sapwoodblade'
IDENTITY = 11417

PARAMETER_SEMANTICS = ('elemental_mastery',)
BUFF_DURATION = 12
ICD_DURATION = 20
# 实际拾取时间取决于走位，未查到标准值，使用默认值；gcsim 默认不拾取，对照时传 pickup_delay=60
LEAF_PICKUP_FRAMES = 60
LEAF_NAME = '种识之叶'
EXCLUSIVE_GROUP = 'leaf_of_consciousness.leaf'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=None):
    """原木刀、森林王器等同效果武器各自的机制索引。"""
    label = f'{name}·{LEAF_NAME}' if name else LEAF_NAME
    return (
        {
            'id': f'weapon:{key}.leaf',
            'name': label,
            'phase': 'on_event / expiry',
            'condition': '装备者触发燃烧、原激化、超激化、蔓激化、绽放、月绽放、超绽放或烈绽放（后台也可触发，20 秒限频）',
            'effect': '产生种识之叶；按帧战斗延迟 60 帧由当前场上角色拾取（显式接口立即由当前场上角色拾取），元素精通提升 12 秒，效果不叠加',
            'implementation': 'gi_simulator.equipment.weapons.leaf_of_consciousness.mechanics:on_reaction',
        },
        {
            'id': f'weapon:{key}.icd',
            'name': '限频结束',
            'phase': 'expiry',
            'condition': '20 秒限频结束',
            'effect': '恢复产生种识之叶的资格',
            'implementation': 'gi_simulator.equipment.weapons.leaf_of_consciousness.mechanics:expire_in_place',
        },
    )


MECHANISMS = mechanisms_for(KEY, '原木刀')
FOREST_REGALIA_MECHANISMS = mechanisms_for('forestregalia', '森林王器')
