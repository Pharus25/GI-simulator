"""纺月的夜歌：身份、件数规则与机制索引。"""
SOURCE = 'artifact:silkenmoonsserenade'
KEY = 'silkenmoonsserenade'
IDENTITY = 15042

EFFECT_2PC = "元素充能效率提高20%。"
EFFECT_4PC = ("造成元素伤害时，获得持续8秒的「月辉明光·崇信」效果：队伍的月兆为初辉/满辉时，队伍中的所有角色的元素精通提高60点/120点。"
              "装备者处于后台时也能触发上述效果。队伍中的角色每拥有一种不同的「月辉明光」效果，队伍中的所有角色触发的月曜反应造成的伤害提升10%。"
              "由「月辉明光」产生的效果无法叠加。")

ENERGY_RECHARGE = 20
DEVOTION_NAME = '月辉明光·崇信'
DEVOTION_DURATION = 8
DEVOTION_MASTERY = {1: 60, 2: 120}
GLEAMING_MOON_BONUS = 10
DEVOTION_GROUP = 'gleaming_moon.devotion'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'energy_recharge': ENERGY_RECHARGE}, 'damage_types': []},),
    'manual': (
        {'pieces': 4, 'stats': {'elemental_mastery': DEVOTION_MASTERY[2]}, 'damage_types': [],
         'condition': '装备者造成元素伤害（后台也可）：全队获得八秒月辉明光·崇信（初辉 60 / 满辉 120 点元素精通），'
                      '期间全队月曜反应伤害提升 10%（同种效果不叠加）。'},
    ),
}

MECHANISMS = (
    {'id': 'artifact:silkenmoonsserenade.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '元素充能效率提高20%',
     'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:silkenmoonsserenade.devotion', 'name': DEVOTION_NAME, 'phase': 'on_hit / on_reaction_damage',
     'condition': '至少装备4件，装备者造成元素伤害，且队伍月兆至少为初辉',
     'effect': '全队元素精通按月兆提升（初辉 60、满辉 120），持续 8 秒；期间全队月曜反应伤害提升 10%，不可叠加',
     'implementation': 'gi_simulator.equipment.artifacts.silken_moons_serenade.mechanics:grant_devotion'},
)
