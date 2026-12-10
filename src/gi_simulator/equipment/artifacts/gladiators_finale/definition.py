"""角斗士的终幕礼：身份、件数规则与机制索引。"""
SOURCE = 'artifact:gladiatorsfinale'
KEY = 'gladiatorsfinale'
IDENTITY = 15001

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "装备该圣遗物套装的角色为单手剑、双手剑、长柄武器角色时，角色普通攻击造成的伤害提高35%。"

ATTACK_BONUS = 18
NORMAL_BONUS = 35
MELEE_WEAPONS = ('WEAPON_SWORD_ONE_HAND', 'WEAPON_CLAYMORE', 'WEAPON_POLE')

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {'damage_bonus': NORMAL_BONUS}, 'damage_types': ['normal'],
         'condition': '装备者为单手剑、双手剑或长柄武器角色（按上游武器类型自动判断）。'},
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:gladiatorsfinale.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '攻击力提高18%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:gladiatorsfinale.normal_bonus',
        'name': '4件套普攻增伤',
        'phase': 'collect',
        'condition': '至少装备4件，装备者为单手剑、双手剑或长柄武器角色',
        'effect': '普通攻击造成的伤害提高35%',
        'implementation': 'gi_simulator.equipment.artifacts.gladiators_finale.mechanics:collect_passive_buffs',
    },
)
