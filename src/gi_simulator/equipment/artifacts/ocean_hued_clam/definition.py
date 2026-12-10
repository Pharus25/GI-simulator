"""海染砗磲：身份、件数规则与机制索引。"""
SOURCE = 'artifact:oceanhuedclam'
KEY = 'oceanhuedclam'
IDENTITY = 15022

EFFECT_2PC = "治疗加成提高15%。"
EFFECT_4PC = ("装备此圣遗物套装的角色对队伍中的角色进行治疗时，将产生持续3秒的海染泡沫，记录治疗的生命值回复量（包括溢出值）。"
              "持续时间结束时，海染泡沫将会爆炸，对周围的敌人造成90%累计回复量的伤害（该伤害结算方式同感电、超导等元素反应，"
              "但不受元素精通、等级或反应伤害加成效果影响）。每3.5秒至多产生一个海染泡沫；海染泡沫至多记录30000点回复量，"
              "含溢出部分的治疗量；自己的队伍中同时至多存在一个海染泡沫。装备此圣遗物套装的角色处于队伍后台时，依然能触发该效果。")

HEALING_BONUS = 15
BUBBLE_DURATION = 3
BUBBLE_INTERVAL = 3.5
DAMAGE_RATIO = 90
MAX_RECORD = 30000
FOAM_NAME = '海染泡沫'
BUBBLE_KEY = 'oceanhuedclam.bubble'
ICD_KEY = 'oceanhuedclam.icd'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'healing_bonus': HEALING_BONUS}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '装备者进行治疗时产生海染泡沫并记录回复量（含溢出），3 秒后爆炸造成 90% 记录量的物理伤害。'},
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:oceanhuedclam.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '治疗加成提高15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:oceanhuedclam.record',
        'name': f'{FOAM_NAME}·记录',
        'phase': 'after_healing',
        'condition': '至少装备4件，装备者进行治疗（含后台）',
        'effect': '记录回复量（含溢出，至多三万）；不在泡沫冷却中时产生持续三秒的海染泡沫，三点五秒内不再产生',
        'implementation': 'gi_simulator.equipment.artifacts.ocean_hued_clam.mechanics:record_healing',
    },
    {
        'id': 'artifact:oceanhuedclam.burst',
        'name': f'{FOAM_NAME}·爆炸',
        'phase': 'expiry',
        'condition': '海染泡沫持续时间结束',
        'effect': '造成百分之九十记录量的物理伤害（只受抗性影响，不计防御、增伤与暴击），并清空记录',
        'implementation': 'gi_simulator.equipment.artifacts.ocean_hued_clam.mechanics:pop_bubble',
    },
)
