"""穹境示现之夜：身份、件数规则与机制索引。"""
SOURCE = 'artifact:nightoftheskysunveiling'
KEY = 'nightoftheskysunveiling'
IDENTITY = 15041

EFFECT_2PC = "元素精通提高80点。"
EFFECT_4PC = ("队伍中附近的角色触发月曜反应时，若装备者在场上，将获得持续4秒的「月辉明光·蓄念」效果：队伍的月兆为初辉/满辉时，"
              "暴击率提升15%/30%。队伍中的角色每拥有一种不同的「月辉明光」效果，队伍中的所有角色触发的月曜反应造成的伤害提升10%。"
              "由「月辉明光」产生的效果无法叠加。")

MASTERY = 80
INTENT_NAME = '月辉明光·蓄念'
INTENT_DURATION = 4
INTENT_CRIT_RATE = {1: 15, 2: 30}
GLEAMING_MOON_BONUS = 10
# 不同套装的「月辉明光」各自计入一次；同一种效果来自多名装备者时不叠加。
INTENT_GROUP = 'gleaming_moon.intent'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_mastery': MASTERY}, 'damage_types': []},),
    'manual': (
        {'pieces': 4, 'stats': {'crit_rate': INTENT_CRIT_RATE[2]}, 'damage_types': [],
         'condition': '装备者在场时队伍触发月曜反应：获得四秒月辉明光·蓄念（初辉 15% / 满辉 30% 暴击率），'
                      '期间全队月曜反应伤害提升 10%（同种效果不叠加）。'},
    ),
}

MECHANISMS = (
    {'id': 'artifact:nightoftheskysunveiling.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '元素精通提高80点',
     'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:nightoftheskysunveiling.intent', 'name': INTENT_NAME, 'phase': 'event',
     'condition': '至少装备4件，装备者在场上时队伍触发月曜反应',
     'effect': '装备者暴击率按月兆提升（初辉 15%、满辉 30%），持续 4 秒；期间全队月曜反应伤害提升 10%，不可叠加',
     'implementation': 'gi_simulator.equipment.artifacts.night_of_the_skys_unveiling.mechanics:grant_intent'},
)
