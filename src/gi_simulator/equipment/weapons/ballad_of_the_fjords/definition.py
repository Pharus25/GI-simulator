"""峡湾长歌：身份、参数语义与机制索引。"""
SOURCE = 'weapon:balladofthefjords'
KEY = 'balladofthefjords'
IDENTITY = 13424
PASSIVE_NAME = '冰原的诸多故事'
MIN_ELEMENTS = 3

# 上游 r1～r5 values：r1 为 120（队伍中至少 3 种不同元素类型时元素精通提升）。
PARAMETER_SEMANTICS = ('elemental_mastery',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key=KEY, name=PASSIVE_NAME):
    """峡湾长歌的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.em_boost',
            'name': name,
            'phase': 'party_buffs',
            'condition': '队伍中存在至少三种不同元素类型的角色（含装备者自身；旅行者按当前元素计）',
            'effect': '常驻提升装备者 120/150/180/210/240 点元素精通',
            'implementation': 'gi_simulator.equipment.weapons.ballad_of_the_fjords.mechanics:party_em_buffs',
        },
    )


MECHANISMS = mechanisms_for()
