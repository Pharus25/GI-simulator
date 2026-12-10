"""被怜爱的少女：身份、件数规则与机制索引。"""
SOURCE = 'artifact:maidenbeloved'
KEY = 'maidenbeloved'
IDENTITY = 14004

EFFECT_2PC = "角色造成的治疗效果提升15%。"
EFFECT_4PC = "施放元素战技或元素爆发后的10秒内，队伍中所有角色受治疗效果加成提高20%。"

HEALING_BONUS = 15
PARTY_INCOMING_HEALING = 20
PARTY_DURATION = 10
EXCLUSIVE_GROUP = 'maidenbeloved'  # gcsim 各角色身上同一个键 maiden-4pc：多名装备者只刷新，不叠加

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'healing_bonus': HEALING_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'incoming_healing_bonus': PARTY_INCOMING_HEALING}, 'damage_types': [],
                'condition': '装备者在场施放元素战技或元素爆发时，全队受治疗加成 +20%，持续 10 秒；多名装备者不叠加，只刷新。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.maidenbeloved'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '治疗加成 +15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.party_incoming_healing', 'name': '4件套全队受治疗加成', 'phase': 'cast',
     'condition': '至少装备4件，装备者在场施放元素战技或元素爆发（追击动作除外）',
     'effect': '全队受治疗加成 +20%，持续 10 秒，不可叠加', 'implementation': f'{_IMPL}.mechanics:grant_party_incoming_healing'},
)
