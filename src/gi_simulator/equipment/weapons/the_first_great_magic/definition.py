"""最初的大魔术：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thefirstgreatmagic'
KEY = 'thefirstgreatmagic'
IDENTITY = 15512

GIMMICK_NAME = '手法'
THEATRICS_NAME = '演技'
MAX_STACKS = 3

# 上游 r1～r5 values：重击增伤、1/2/3 层「手法」攻击力、1/2/3 层「演技」移速
PARAMETER_SEMANTICS = (
    'charged_damage_bonus',
    'gimmick_atk_1',
    'gimmick_atk_2',
    'gimmick_atk_3',
    'theatrics_spd_1',
    'theatrics_spd_2',
    'theatrics_spd_3',
)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.the_first_great_magic.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.charged',
        'name': '伟大者帕西法尔·重击增伤',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '重击造成的伤害按精炼提升',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.gimmick',
        'name': f'{GIMMICK_NAME} / {THEATRICS_NAME}',
        'phase': 'party_buffs',
        'condition': '队伍中同元素角色（含自身，至多 3）计「手法」，异元素角色（至多 3）计「演技」',
        'effect': '「手法」1/2/3 层按精炼提升攻击力；「演技」移动速度加成当前不模拟',
        'implementation': f'{_MODULE}:party_gimmick_buffs',
    },
)
