"""炉火融炼之心：身份、件数规则与机制索引。"""
SOURCE = 'artifact:heartofthefurnace'
KEY = 'heartofthefurnace'
IDENTITY = 15048

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = ("装备者触发星烁反应或造成星烁反应伤害后的12秒内，攻击力提升12%，队伍中附近的所有角色造成的星烁反应伤害提升50%。"
              "装备者处于后台时也能触发上述效果。同名圣遗物套装产生的伤害加成效果无法叠加。")

ATTACK_BONUS = 18
FORGE_ATTACK = 12
STELLAR_BONUS = 50
DURATION = 12
FORGE_NAME = '炉火融炼之心'
# 多名装备者的星烁反应增伤不叠加（gcsim 同名 ReactBonusMod 互相覆盖）；攻击力加成各归各的装备者。
STELLAR_GROUP = 'heartofthefurnace.stellar'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'attack_percent': FORGE_ATTACK}, 'damage_types': [],
                'condition': '装备者触发星烁反应（星超导、星扩散）或造成星烁反应伤害后 12 秒（后台也能触发，再次触发刷新）：'
                             '装备者攻击力 +12%，全队星烁反应伤害 +50%（多名装备者不叠加）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.heartofthefurnace.mechanics'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力 +18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.forge', 'name': '星烁触发', 'phase': 'event / on_reaction_damage',
     'condition': '至少装备4件，装备者触发星超导、星扩散，或造成星烁反应伤害（含直接伤害；不要求在场）',
     'effect': '12 秒内装备者攻击力 +12%，全队星烁反应伤害 +50%（同名套装不叠加），再次触发刷新',
     'implementation': f'{_IMPL}:grant_forge'},
)
