"""碎链：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:chainbreaker'
KEY = 'chainbreaker'
IDENTITY = 15431

PASSIVE_NAME = '花与落羽的长歌'
PARAMETER_SEMANTICS = ('attack_percent_per_stack', 'elemental_mastery')
EM_THRESHOLD = 3


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.chainbreaker',
        'name': PASSIVE_NAME,
        'phase': 'party_buffs',
        'condition': '队伍中每有一名纳塔角色或与装备者元素类型不同的角色（含装备者自身，同时满足只计 1 次）',
        'effect': '每名符合条件的角色提升 4.8%～9.6% 攻击力；不少于 3 名时元素精通提升 24～48 点',
        'implementation': 'gi_simulator.equipment.weapons.chainbreaker.mechanics:chainbreaker_buffs',
    },
)
