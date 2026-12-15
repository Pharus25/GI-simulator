"""船坞长剑与同效果武器（便携动力锯等）：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:thedockhandsassistant'
KEY = 'thedockhandsassistant'
IDENTITY = 11427

PARAMETER_SEMANTICS = ('em_per_symbol', 'energy_per_symbol')
PASSIVE_NAME = '船工号子'
SYMBOL_DURATION = 30
BUFF_DURATION = 10
ICD_DURATION = 15
ENERGY_DELAY = 2
ENERGY_DELAY_FRAMES = ENERGY_DELAY * 60
MAX_SYMBOLS = 3

_DESCRIPTION_TEMPLATE = (
    "受到治疗或进行治疗时，将赋予一枚坚忍标记，持续30秒，至多拥有三枚坚忍标记。"
    "施放元素战技或元素爆发时，将消耗所有的坚忍标记，产生持续10秒的「奋起」效果："
    "每枚消耗的坚忍标记提高{values[0]}点元素精通，并在效果产生2秒后，"
    "每枚消耗的坚忍标记为装备者恢复{values[1]}点元素能量。"
    "每15秒至多触发一次奋起效果；角色处于队伍后台时也能获得坚忍标记。"
)

WEAPON_SPECS = {
    'thedockhandsassistant': {
        'passive_name': '船工号子',
        'description_template': _DESCRIPTION_TEMPLATE,
    },
    'portablepowersaw': {
        'passive_name': '船工号子',
        'description_template': _DESCRIPTION_TEMPLATE,
    },
}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, passive_name=None):
    """同效果的坚忍标记系列武器各自的机制索引。"""
    source = f'weapon:{key}'
    name = passive_name or WEAPON_SPECS[key]['passive_name']
    return (
        {
            'id': f'{source}.symbols',
            'name': f'{name}·坚忍标记',
            'phase': 'on_party_healing / expiry',
            'condition': '装备者受到非零治疗或进行非零治疗（后台也可获得，全队治疗逐个受治疗者计层）',
            'effect': '获得 1 枚坚忍标记（至多 3 枚，共用 30 秒持续时间，每次获得刷新）',
            'implementation': 'gi_simulator.equipment.weapons.the_dockhands_assistant.mechanics:gain_symbols',
        },
        {
            'id': f'{source}.roused',
            'name': f'{name}·奋起',
            'phase': 'on_cast / battle',
            'condition': '装备者在场施放元素战技或元素爆发且拥有至少 1 枚坚忍标记（15 秒限频，后续动作不触发）',
            'effect': '消耗全部坚忍标记，按消耗枚数提升元素精通 10 秒，并在 2 秒后为装备者恢复能量（切人后仍生效）',
            'implementation': 'gi_simulator.equipment.weapons.the_dockhands_assistant.mechanics:cast_handler',
        },
        {
            'id': f'{source}.expiry',
            'name': '标记或限频结束',
            'phase': 'expiry',
            'condition': '30 秒坚忍标记或 15 秒限频结束',
            'effect': '清空未消耗的坚忍标记或恢复奋起触发资格',
            'implementation': 'gi_simulator.equipment.weapons.the_dockhands_assistant.mechanics:expire_in_place',
        },
    )


MECHANISMS = mechanisms_for(KEY)
PORTABLE_POWER_SAW_MECHANISMS = mechanisms_for('portablepowersaw')
