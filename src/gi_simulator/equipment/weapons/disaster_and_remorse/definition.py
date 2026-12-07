"""灾悔：身份、参数语义与机制索引。"""
SOURCE = 'weapon:disasterandremorse'
KEY = 'disasterandremorse'
IDENTITY = 13517

PATH_NAME = '纷争之途'
UNFORGIVABLE_NAME = '无赦'
IRREPARABLE_NAME = '无愈'

PATH_DURATION = 17
BUFF_DURATION = 3
COOLDOWN_SECONDS = 18
EXTEND_DURATION = 1
EXTEND_ICD = 0.1
RITE_MULTIPLIER = 1.75  # 魔导·秘仪：上述所有伤害提升效果提升 75%

PATH_KEY = f'{KEY}.path'
UNFORGIVABLE_KEY = f'{KEY}.unforgivable'
IRREPARABLE_KEY = f'{KEY}.irreparable'
COOLDOWN_KEY = f'{KEY}.cooldown'
NA_CA_ICD_KEY = f'{KEY}.na_ca_icd'
SKILL_BURST_ICD_KEY = f'{KEY}.skill_burst_icd'

PARAMETER_SEMANTICS = ('normal_charged_damage_bonus', 'skill_burst_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.disaster_and_remorse.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.trigger',
        'name': '祸咎一击',
        'phase': 'cast',
        'condition': '装备者在场施放元素战技（每 18 秒至多一次）',
        'effect': '获得 17 秒「纷争之途」及各 3 秒的「无赦」（普攻/重击增伤）与「无愈」（战技/爆发增伤）；魔导·秘仪时提升 75%',
        'implementation': f'{_MODULE}:trigger_on_skill',
    },
    {
        'id': f'{SOURCE}.extend',
        'name': '纷争延继',
        'phase': 'hit',
        'condition': '「纷争之途」期间，普攻/重击命中延长「无愈」1 秒，战技/爆发命中延长「无赦」1 秒（各自每 0.1 秒至多一次）',
        'effect': '延长对应效果持续时间 1 秒',
        'implementation': f'{_MODULE}:extend_on_hit',
    },
    {
        'id': f'{SOURCE}.leave',
        'name': '退场解除',
        'phase': 'transition',
        'condition': '装备者退场或「纷争之途」结束',
        'effect': '解除「无赦」与「无愈」效果',
        'implementation': f'{_MODULE}:clear_on_transition',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '持续时间或冷却/延长间隔结束',
        'effect': '清除对应状态或恢复触发资格',
        'implementation': f'{_MODULE}:expire_disaster_and_remorse',
    },
)
