"""影中沉凝的幻灭：身份、件数规则与机制索引。"""
SOURCE = 'artifact:disenchantmentindeepshadow'
KEY = 'disenchantmentindeepshadow'
IDENTITY = 15046

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "超导反应造成的伤害提升80%，星超导反应造成的伤害提升40%；装备者攻击受到超导或星超导反应影响的敌人时，本次攻击的暴击率提高16%。"

ATTACK_PERCENT = 18
SUPERCONDUCT_BONUS = 80
STELLAR_CONDUCT_BONUS = 40
CRIT_RATE = 16
# 「受到超导或星超导影响」：敌人身上有超导物理减抗；星超导领域每轮施加的是同一效果（见 docs/reactions.md），gcsim 同样以减抗状态判断。
SHRED_EFFECT_ID = 'reaction.superconduct'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'attack_percent': ATTACK_PERCENT}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'crit_rate': CRIT_RATE},
            'damage_types': [],
            'condition': '超导 +80%、星超导 +40% 以反应修正常驻作用于装备者；装备者命中带有超导减抗（含星超导领域）的敌人时本次暴击率 +16%。',
        },
    ),
}

MECHANISMS = (
    {'id': 'artifact:disenchantmentindeepshadow.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '攻击力提高18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:disenchantmentindeepshadow.reaction_bonus', 'name': '4件套超导与星超导伤害', 'phase': 'collect',
     'condition': '至少装备4件，装备者参与的超导或星超导伤害', 'effect': '超导反应伤害提升80%，星超导提升40%',
     'implementation': 'gi_simulator.equipment.artifacts.disenchantment_in_deep_shadow.mechanics:collect_passive_buffs'},
    {'id': 'artifact:disenchantmentindeepshadow.crit', 'name': '4件套命中暴击率', 'phase': 'hit',
     'condition': '至少装备4件，敌人带有超导减抗（含星超导领域）', 'effect': '装备者本次攻击暴击率提高16%',
     'implementation': 'gi_simulator.equipment.artifacts.disenchantment_in_deep_shadow.mechanics:hit_crit_bonus'},
)
