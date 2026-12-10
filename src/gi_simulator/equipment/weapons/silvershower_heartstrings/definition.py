"""白雨心弦：身份、参数语义与机制索引。"""
SOURCE = 'weapon:silvershowerheartstrings'
KEY = 'silvershowerheartstrings'
IDENTITY = 15513

BUFF_NAME = '疗护'
SKILL_DURATION = 25
BOND_DURATION = 25
HEALING_DURATION = 20
LINGER_DURATION = 4

SKILL_KEY = f'{KEY}.skill'
BOND_KEY = f'{KEY}.bond'
HEALING_KEY = f'{KEY}.healing'
BURST_CR_LINGER_KEY = f'{KEY}.burst_cr_linger'

# 上游 r1～r5 values：1/2/3 层生命值加成、满层爆发暴击率加成
PARAMETER_SEMANTICS = ('hp_1', 'hp_2', 'hp_3', 'burst_crit_rate')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.silvershower_heartstrings.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.skill',
        'name': f'{BUFF_NAME}·元素战技',
        'phase': 'cast',
        'condition': '装备者在场施放元素战技',
        'effect': '获得 1 层持续 25 秒的「疗护」（独立计时）',
        'implementation': f'{_MODULE}:gain_skill_stack',
    },
    {
        'id': f'{SOURCE}.bond',
        'name': f'{BUFF_NAME}·生命之契',
        'phase': 'on_health_events',
        'condition': '装备者生命之契的数值增加（后台亦可触发）',
        'effect': '获得 1 层持续 25 秒的「疗护」（独立计时）',
        'implementation': f'{_MODULE}:gain_bond_stack',
    },
    {
        'id': f'{SOURCE}.healing',
        'name': f'{BUFF_NAME}·治疗',
        'phase': 'healing',
        'condition': '装备者进行治疗（后台亦可触发）',
        'effect': '获得 1 层持续 20 秒的「疗护」（独立计时）',
        'implementation': f'{_MODULE}:gain_healing_stack',
    },
    {
        'id': f'{SOURCE}.hp',
        'name': f'{BUFF_NAME}·生命值',
        'phase': 'buffs',
        'condition': '持有 1/2/3 层「疗护」',
        'effect': '按层数提升生命值上限',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.burst_crit',
        'name': f'{BUFF_NAME}·爆发暴击',
        'phase': 'buffs',
        'snapshot': 'live',
        'condition': '持有 3 层「疗护」或掉层后 4 秒内',
        'effect': '元素爆发暴击率提升，掉层后保留 4 秒（命中时实时读取）',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{BUFF_NAME}结束',
        'phase': 'expiry',
        'condition': '各层独立持续时间或 4 秒爆发暴击保留时间结束',
        'effect': '移除对应层数（若从 3 层掉落则保留爆发暴击 4 秒）或移除爆发暴击保留',
        'implementation': f'{_MODULE}:expire_silvershower_heartstrings',
    },
)
