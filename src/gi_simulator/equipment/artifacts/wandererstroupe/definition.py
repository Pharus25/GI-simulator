"""流浪大地的乐团：身份、件数规则与机制索引。"""
SOURCE = 'artifact:wandererstroupe'
KEY = 'wandererstroupe'
IDENTITY = 15003

EFFECT_2PC = "元素精通提高80点。"
EFFECT_4PC = "装备该圣遗物套装的角色为法器、弓箭角色时，角色重击造成的伤害提高35%。"

ELEMENTAL_MASTERY = 80
CHARGED_BONUS = 35
WEAPON_TYPES = ('WEAPON_CATALYST', 'WEAPON_BOW')

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_mastery': ELEMENTAL_MASTERY}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': CHARGED_BONUS}, 'damage_types': ['charged'],
                'condition': '装备者为法器或弓角色时重击伤害 +35%（按上游角色记录的武器类型判断）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.wandererstroupe'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '元素精通 +80', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.charged_bonus', 'name': '法器 / 弓角色重击增伤', 'phase': 'collect',
     'condition': '至少装备4件，装备者为法器或弓角色', 'effect': '重击伤害 +35%',
     'implementation': f'{_IMPL}.mechanics:collect_passive_buffs'},
)
