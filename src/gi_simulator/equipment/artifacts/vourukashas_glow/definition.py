"""花海甘露之光：身份、件数规则与机制索引。"""
SOURCE = 'artifact:vourukashasglow'
KEY = 'vourukashasglow'
IDENTITY = 15030

EFFECT_2PC = "生命值提升20%。"
EFFECT_4PC = ("元素战技与元素爆发造成的伤害提升10%；装备者受到伤害后的5秒内，上述伤害提升效果提高80%，该提高效果至多叠加5层，"
              "每层持续时间独立计算，处于队伍后台时依然能触发该效果。")
HP_PERCENT = 20
BASE_BONUS = 10
STACK_RATIO = 80
MAX_STACKS = 5
STACK_DURATION = 5

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'hp_percent': HP_PERCENT}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': ['skill', 'burst'],
                'condition': '战技与爆发伤害 +10%；受到伤害后每层再提高 80%（5 秒，至多 5 层，各自计时）。'},),
}

MECHANISMS = (
    {'id': 'artifact:vourukashasglow.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '生命值提升20%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:vourukashasglow.bonus', 'name': '战技与爆发增伤', 'phase': 'collect',
     'condition': '至少装备4件', 'effect': '元素战技与元素爆发伤害提升 10%，每层受伤层数再提高 80%',
     'implementation': 'gi_simulator.equipment.artifacts.vourukashas_glow.mechanics:collect_buffs'},
    {'id': 'artifact:vourukashasglow.stacks', 'name': '受伤叠层', 'phase': 'on_health_events',
     'condition': '装备者受到伤害（扣血原因 damage）', 'effect': '获得一层，持续 5 秒，至多 5 层、各自计时',
     'implementation': 'gi_simulator.equipment.artifacts.vourukashas_glow.mechanics:on_health_events'},
)
