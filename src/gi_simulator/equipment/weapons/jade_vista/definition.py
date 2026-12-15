"""悬黎千钧：身份、参数语义与机制索引。"""
SOURCE = 'weapon:jadevista'
KEY = 'jadevista'
IDENTITY = 15435
PASSIVE_NAME = '缀夜为烛'
MAX_STACKS = 3

# 上游 r1～r5 values：elemental_mastery 为固定值（r1=64），attack_percent 为百分点（r1=12%）。
PARAMETER_SEMANTICS = ('elemental_mastery', 'attack_percent')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.party_stats',
        'name': PASSIVE_NAME,
        'phase': 'party_buffs',
        'condition': '队伍中除装备者外的其余成员按元素类型是否与装备者相同计层（总计至多 3 层，同元素优先）',
        'effect': '每名同元素队友提升元素精通，每名异元素队友提升攻击力百分比',
        'implementation': 'gi_simulator.equipment.weapons.jade_vista.mechanics:party_element_buffs',
    },
)
