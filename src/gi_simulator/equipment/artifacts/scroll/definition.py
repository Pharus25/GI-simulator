"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'artifact:scrolloftheheroofcindercity'
KEY = 'scrolloftheheroofcindercity'
IDENTITY = 15037


BURST_ENERGY = 6
REACTION_BONUS = 12
REACTION_DURATION = 15
NIGHTSOUL_BONUS = 28
NIGHTSOUL_DURATION = 20

PARAMETER_SEMANTICS = ()

ARTIFACT_RULES = {
    'automatic': (
    ),
    'manual': (
        {
            'pieces': 2,
            'stats': {},
            'damage_types': [],
            'condition': '显式夜魂迸发事件恢复6点能量。',
        },
        {
            'pieces': 4,
            'stats': {},
            'damage_types': [],
            'condition': '显式反应事件产生12%增伤；夜魂加持另有28%，独立到期。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:scrolloftheheroofcindercity.nightsoul_energy',
        'name': '夜魂迸发回能',
        'phase': 'event',
        'condition': '至少装备2件且收到显式夜魂迸发事件',
        'effect': '为装备者恢复6点能量',
        'implementation': 'gi_simulator.equipment.artifacts.scroll.mechanics:restore_nightsoul_energy',
    },
    {
        'id': 'artifact:scrolloftheheroofcindercity.reaction_bonus',
        'name': '反应元素增伤',
        'phase': 'event',
        'condition': '装备者触发反应、至少装备4件、反应包含自身元素',
        'effect': '全队获得反应元素12%增伤15秒；夜魂加持额外28%增伤20秒，两档独立到期',
        'implementation': 'gi_simulator.equipment.artifacts.scroll.mechanics:grant_reaction_bonuses',
    },
)
