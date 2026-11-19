"""沉沦之心：身份、件数规则与机制索引。"""
SOURCE = 'artifact:heartofdepth'
KEY = 'heartofdepth'
IDENTITY = 15016

EFFECT_2PC = "获得15%水元素伤害加成。"
EFFECT_4PC = "施放元素战技后的15秒内，普通攻击与重击造成的伤害提高30%。"

HYDRO_BONUS = 15
ATTACK_BONUS = 30
WINDOW_DURATION = 15
WINDOW_KEY = 'heartofdepth.window'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'hydro': HYDRO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'damage_bonus': ATTACK_BONUS},
            'damage_types': ['normal', 'charged'],
            'condition': '装备者施放元素战技后十五秒内（EquipmentState 记录窗口，按帧战斗自动到期）。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:heartofdepth.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '水元素伤害加成15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:heartofdepth.window',
        'name': '4件套施放战技',
        'phase': 'cast',
        'condition': '至少装备4件，装备者施放元素战技（追击动作除外）',
        'effect': '开启或刷新十五秒窗口',
        'implementation': 'gi_simulator.equipment.artifacts.heart_of_depth.mechanics:open_window',
    },
    {
        'id': 'artifact:heartofdepth.attack_bonus',
        'name': '4件套普攻重击增伤',
        'phase': 'collect',
        'condition': '窗口存在',
        'effect': '普通攻击与重击伤害提高30%',
        'implementation': 'gi_simulator.equipment.artifacts.heart_of_depth.mechanics:collect_passive_buffs',
    },
    {
        'id': 'artifact:heartofdepth.expiry',
        'name': '窗口结束',
        'phase': 'expiry',
        'condition': '十五秒到期',
        'effect': '移除普攻重击增伤',
        'implementation': 'gi_simulator.equipment.artifacts.heart_of_depth.mechanics:expire_heart_of_depth',
    },
)
