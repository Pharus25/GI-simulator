"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'artifact:goldentroupe'
KEY = 'goldentroupe'
IDENTITY = 15032


RESERVE_SKILL_BONUS = 25
ENTRY_WINDOW_DURATION = 2

PARAMETER_SEMANTICS = ()

ARTIFACT_RULES = {
    'automatic': (
        {
            'pieces': 2,
            'stats': {'damage_bonus': 20},
            'damage_types': ['skill'],
        },
        {
            'pieces': 4,
            'stats': {'damage_bonus': 25},
            'damage_types': ['skill'],
        },
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'damage_bonus': 25},
            'damage_types': ['skill'],
            'condition': '后台由 off_field 自动判断；登场两秒内由 EquipmentState.golden_troupe.recent_switch 显式表示。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:goldentroupe.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '元素战技伤害加成20%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:goldentroupe.static_4pc',
        'name': '4件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备4件',
        'effect': '元素战技伤害加成25%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:goldentroupe.reserve_skill',
        # gcsim 中为命中时结算的攻击修正：锁面板的持续伤害（如奥兹）也按命中时是否在后台判断。
        'snapshot': 'live',
        'name': '后台战技加成',
        'phase': 'collect',
        'condition': '本次为战技伤害且装备者在后台或登场2秒内',
        'effect': '额外提供25%元素战技伤害加成',
        'implementation': 'gi_simulator.equipment.artifacts.golden_troupe.mechanics:collect_passive_buffs',
    },
    {
        'id': 'artifact:goldentroupe.entry_window',
        'name': '登场窗口',
        'phase': 'switch',
        'condition': '装备者登场或退场',
        'effect': '登场刷新2秒近期切人状态，退场清除该状态',
        'implementation': 'gi_simulator.equipment.artifacts.golden_troupe.mechanics:update_switch_window',
    },
)
