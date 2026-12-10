"""黑曜秘典：身份、件数规则与机制索引。"""
SOURCE = 'artifact:obsidiancodex'
KEY = 'obsidiancodex'
IDENTITY = 15038

EFFECT_2PC = "装备者处于夜魂加持状态，并且在场上时，造成的伤害提高15%。"
EFFECT_4PC = "装备者在场上消耗1点夜魂值后，暴击率提高40%，持续6秒。该效果每1秒至多触发一次。"
DAMAGE_BONUS = 15
CRIT_RATE = 40
DURATION = 6
INTERVAL = 1

ARTIFACT_RULES = {
    'automatic': (),
    'manual': ({'pieces': 2, 'stats': {'damage_bonus': DAMAGE_BONUS}, 'damage_types': [],
                'condition': '装备者处于夜魂加持状态且在场上时。'},
               {'pieces': 4, 'stats': {'crit_rate': CRIT_RATE}, 'damage_types': [],
                'condition': '装备者在场上累计消耗 1 点夜魂值后 6 秒（1 秒一次）。'}),
}

MECHANISMS = (
    {'id': 'artifact:obsidiancodex.blessing', 'name': '2件套·夜魂加持增伤', 'phase': 'buffs',
     'condition': '至少装备2件，装备者处于夜魂加持且在场', 'effect': '造成的伤害提高 15%',
     'implementation': 'gi_simulator.equipment.artifacts.obsidian_codex.mechanics:collect'},
    {'id': 'artifact:obsidiancodex.crit', 'name': '4件套·消耗夜魂值', 'phase': 'event',
     'condition': '至少装备4件，装备者在场时累计消耗 1 点夜魂值（1 秒一次）', 'effect': '暴击率提高 40%，持续 6 秒',
     'implementation': 'gi_simulator.equipment.artifacts.obsidian_codex.mechanics:on_consume'},
)
