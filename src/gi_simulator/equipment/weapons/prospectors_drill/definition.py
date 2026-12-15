"""勘探钻机：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:prospectorsdrill'
KEY = 'prospectorsdrill'
IDENTITY = 13427

PASSIVE_NAME = '石匠号子'
BUFF_NAME = '抗争'
PARAMETER_SEMANTICS = ('attack_percent_per_symbol', 'elemental_damage_bonus_per_symbol')
SYMBOL_DURATION = 30
BUFF_DURATION = 10
ICD_DURATION = 15
MAX_SYMBOLS = 3

SYMBOL_KEY = 'prospectorsdrill.symbol'
ICD_KEY = 'prospectorsdrill.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.symbols',
        'name': f'{PASSIVE_NAME}·团结标记',
        'phase': 'on_party_healing / expiry',
        'condition': '装备者受到实际恢复量大于 0 的治疗或进行实际恢复量大于 0 的治疗（后台也可获得，全队治疗逐个受治疗者计层）',
        'effect': '获得 1 枚团结标记（至多 3 枚，共用 30 秒持续时间，每次获得刷新）',
        'implementation': 'gi_simulator.equipment.weapons.prospectors_drill.mechanics:gain_symbols',
    },
    {
        'id': f'{SOURCE}.struggle',
        'name': f'{PASSIVE_NAME}·{BUFF_NAME}',
        'phase': 'on_cast',
        'condition': '装备者在场施放元素战技或元素爆发且拥有至少 1 枚团结标记（15 秒限频，后续动作不触发）',
        'effect': '消耗全部团结标记，每枚标记提升 3%～7% 攻击力与 7%～13% 所有元素伤害加成，持续 10 秒',
        'implementation': 'gi_simulator.equipment.weapons.prospectors_drill.mechanics:cast_handler',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '标记或限频结束',
        'phase': 'expiry',
        'condition': '30 秒团结标记或 15 秒限频结束',
        'effect': '清空未消耗的团结标记或恢复抗争触发资格',
        'implementation': 'gi_simulator.equipment.weapons.prospectors_drill.mechanics:expire_in_place',
    },
)
