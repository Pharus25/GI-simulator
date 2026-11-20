"""天之美赐：身份、件数规则与机制索引。"""
SOURCE = 'artifact:celestialgift'
KEY = 'celestialgift'
IDENTITY = 15045

EFFECT_2PC = "元素充能效率提高20%。"
EFFECT_4PC = ("若装备者已经完成了魔女的课业，则施放元素战技后，会获得「天光之引」效果：依据装备者的元素类型，使队伍中附近的所有角色获得20%对应元素伤害加成，"
              "持续20秒。装备者处于后台时也能触发上述效果，同名圣遗物套装产生的伤害加成效果无法叠加。\n"
              "·队伍拥有「魔导·秘仪」效果时，「天光之引」效果将会升级为「凡世颂歌」，除装备者的元素类型外，还会依据队伍中自己的当前场上角色的元素类型，"
              "使队伍中附近的所有角色获得对应元素伤害加成，且上述两种元素伤害加成提升至40%，同元素类型的元素伤害加成效果无法叠加。")

ENERGY_RECHARGE = 20
GUIDANCE_NAME = '天光之引'
HYMN_NAME = '凡世颂歌'
BONUS = 20
RITE_BONUS = 40
DURATION = 20
WINDOW_KEY = 'celestialgift.window'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'energy_recharge': ENERGY_RECHARGE}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'elemental_damage_bonus': {}},
            'damage_types': [],
            'condition': ('装备者为魔女会成员（catalog.affiliations）且施放元素战技后二十秒：全队获得装备者元素伤害加成 20%；'
                          '队伍有魔导·秘仪（至少两名魔女会成员）时提升至 40%，并另按当前场上角色元素提供 40%；同元素不叠加。'),
        },
    ),
}

MECHANISMS = (
    {'id': 'artifact:celestialgift.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '元素充能效率提高20%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:celestialgift.guidance', 'name': GUIDANCE_NAME, 'phase': 'cast',
     'condition': '至少装备4件，装备者为魔女会成员并施放元素战技', 'effect': '二十秒内全队获得装备者元素类型的伤害加成；同名套装同元素不叠加',
     'implementation': 'gi_simulator.equipment.artifacts.celestial_gift.mechanics:grant_guidance'},
    {'id': 'artifact:celestialgift.hymn', 'name': HYMN_NAME, 'phase': 'party_buffs',
     'condition': '天光之引期间队伍有魔导·秘仪', 'effect': '加成提升至 40%，并按当前场上角色的元素类型为全队另加 40%（与装备者元素相同时不重复）',
     'implementation': 'gi_simulator.equipment.artifacts.celestial_gift.mechanics:active_element_buffs'},
    {'id': 'artifact:celestialgift.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '二十秒结束', 'effect': '清除按当前场上角色元素的加成',
     'implementation': 'gi_simulator.equipment.artifacts.celestial_gift.mechanics:expire_celestial_gift'},
)
