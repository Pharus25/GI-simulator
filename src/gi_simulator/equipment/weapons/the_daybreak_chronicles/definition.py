"""黎明破晓之史：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thedaybreakchronicles'
KEY = 'thedaybreakchronicles'
IDENTITY = 15515

BUFF_NAME = '渐起的晓风'
MAX_STACKS = 6
BASE_STACK_GAIN = 1
# 魔导·秘仪：本地描述为「改为使所有类别的伤害提升效果提升 20%」（三类各 +2 层并各自刷新衰减）；
# gcsim daybreakAddBuff 仅给命中类别 +2 层，此处按本地描述实现。
RITE_STACK_GAIN = 2
DECAY_INTERVAL = 1
HIT_ICD = 0.1

NORMAL_DECAY_KEY = f'{KEY}.normal_decay'
SKILL_DECAY_KEY = f'{KEY}.skill_decay'
BURST_DECAY_KEY = f'{KEY}.burst_decay'
NORMAL_ICD_KEY = f'{KEY}.normal_icd'
SKILL_ICD_KEY = f'{KEY}.skill_icd'
BURST_ICD_KEY = f'{KEY}.burst_icd'

# 上游 r1～r5 values：初始/上限增伤、每秒衰减、每次命中提升、上限增伤、魔导·秘仪每次提升
PARAMETER_SEMANTICS = (
    'initial_damage_bonus',
    'decay_per_second',
    'gain_per_hit',
    'max_damage_bonus',
    'rite_gain_per_hit',
)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.the_daybreak_chronicles.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.buffs',
        'name': BUFF_NAME,
        'phase': 'buffs',
        'snapshot': 'live',
        'condition': '普攻、战技、爆发各自持有 0～6 层（初始各 6 层，战斗中每秒衰减 1 层；命中时实时读取）',
        'effect': '按各自当前层数提升对应类别伤害',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.hit',
        'name': f'{BUFF_NAME}·命中叠层',
        'phase': 'party_hit',
        'condition': '装备者的普攻、战技或爆发命中敌人前（后台亦可，每类每 0.1 秒至多一次）',
        'effect': '加层并刷新衰减计时：普通为对应类别 +1 层；魔导·秘仪时普攻/战技/爆发全类别各 +2 层，上限 6 层（本次命中即生效）',
        'implementation': f'{_MODULE}:gain_stack_on_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{BUFF_NAME}·衰减与间隔',
        'phase': 'expiry',
        'condition': '每秒衰减或 0.1 秒同类命中间隔结束',
        'effect': '对应类别层数减 1 或恢复同类命中叠层资格',
        'implementation': f'{_MODULE}:expire_the_daybreak_chronicles',
    },
)
