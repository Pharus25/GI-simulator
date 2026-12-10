"""冬极白星：身份、参数语义与机制索引。"""
SOURCE = 'weapon:polarstar'
KEY = 'polarstar'
IDENTITY = 15507
PASSIVE_NAME = '极昼的先兆者'
STACK_NAME = '白夜极星'
STACK_DURATION = 12
DAMAGE_TYPES = ('skill', 'burst')
STACK_TYPES = ('normal', 'charged', 'skill', 'burst')
STACK_KEYS = {kind: f'{KEY}.{kind}' for kind in STACK_TYPES}

# 上游 r1～r5 values 解析后（百分点）：r1 为 12% 与 10/20/30/48%。
PARAMETER_SEMANTICS = (
    'skill_burst_damage_bonus',
    'attack_one_stack',
    'attack_two_stacks',
    'attack_three_stacks',
    'attack_four_stacks',
)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.polar_star.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_burst_bonus',
        'name': f'{PASSIVE_NAME}·战技与爆发增伤',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '元素战技和元素爆发造成的伤害按精炼提高',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.stacks',
        'name': STACK_NAME,
        'phase': 'hit',
        'condition': '装备者在场时，普通攻击、重击、元素战技或元素爆发命中敌人',
        'effect': '产生对应类型的 1 层白夜极星（各自独立持续 12 秒），按总层数提高攻击力',
        'implementation': f'{_MECHANICS}:gain_stack',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{STACK_NAME}到期',
        'phase': 'expiry',
        'condition': '某类白夜极星持续 12 秒到期',
        'effect': '移除对应类型的白夜极星层数',
        'implementation': f'{_MECHANICS}:expire_polar_star',
    },
)
