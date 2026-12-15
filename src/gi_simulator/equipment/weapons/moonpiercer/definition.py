"""贯月矢：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:moonpiercer'
KEY = 'moonpiercer'
IDENTITY = 13417

PASSIVE_NAME = '幽林月影'
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 12
ICD_DURATION = 20
# 实际拾取时间取决于走位，未查到标准值，使用默认值；gcsim 默认不拾取，对照时传 pickup_delay=60
LEAF_PICKUP_FRAMES = 60
LEAF_NAME = '苏生之叶'
EXCLUSIVE_GROUP = 'moonpiercer.leaf'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.leaf',
        'name': f'贯月矢·{LEAF_NAME}',
        'phase': 'on_event / expiry',
        'condition': '装备者触发燃烧、原激化、超激化、蔓激化、绽放、月绽放、超绽放或烈绽放（后台也可触发，20 秒限频）',
        'effect': '产生苏生之叶；按帧战斗延迟 60 帧由当前场上角色拾取（显式接口立即由当前场上角色拾取），攻击力提升 12 秒，效果不叠加',
        'implementation': 'gi_simulator.equipment.weapons.moonpiercer.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.icd',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '20 秒限频结束',
        'effect': '恢复产生苏生之叶的资格',
        'implementation': 'gi_simulator.equipment.weapons.moonpiercer.mechanics:expire_in_place',
    },
)
