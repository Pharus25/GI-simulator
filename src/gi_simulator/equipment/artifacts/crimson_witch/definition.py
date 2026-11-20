"""炽烈的炎之魔女：身份、件数规则与机制索引。"""
SOURCE = 'artifact:crimsonwitchofflames'
KEY = 'crimsonwitchofflames'
IDENTITY = 15006

EFFECT_2PC = "获得15%火元素伤害加成。"
EFFECT_4PC = ("超载、燃烧、烈绽放反应造成的伤害提升40%，蒸发、融化反应的加成系数提高15%。"
              "施放元素战技后的10秒内，2件套的效果提高50%，该效果最多叠加3次。")

PYRO_BONUS = 15
TRANSFORMATIVE_BONUS = 40
AMPLIFYING_BONUS = 15
STACK_RATIO = 50
STACK_DURATION = 10
MAX_STACKS = 3
STACKS_KEY = 'crimsonwitchofflames.stacks'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'pyro': PYRO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {'reaction_bonus': AMPLIFYING_BONUS}, 'damage_types': [],
         'condition': '常驻：蒸发、融化加成系数提高；超载、燃烧、烈绽放伤害提高 40%（反应修正）。'},
        {'pieces': 4, 'stats': {'elemental_damage_bonus': {'pyro': PYRO_BONUS * STACK_RATIO / 100 * MAX_STACKS}},
         'damage_types': [],
         'condition': '装备者在场施放元素战技后 10 秒内，每层提高二件套效果的 50%，至多 3 层（再次施放刷新时间）。'},
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:crimsonwitchofflames.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '火元素伤害加成15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:crimsonwitchofflames.reactions',
        'name': '4件套反应加成',
        'phase': 'collect',
        'condition': '至少装备4件',
        'effect': '超载、燃烧、烈绽放伤害提高40%；蒸发、融化加成系数提高15%',
        'implementation': 'gi_simulator.equipment.artifacts.crimson_witch.mechanics:collect_passive_buffs',
    },
    {
        'id': 'artifact:crimsonwitchofflames.stacks',
        'name': '4件套战技叠层',
        'phase': 'cast',
        'condition': '至少装备4件，装备者在场施放元素战技',
        'effect': '获得一层（至多三层），十秒内每层火元素伤害加成提高7.5%，再次获得时刷新',
        'implementation': 'gi_simulator.equipment.artifacts.crimson_witch.mechanics:gain_stack',
    },
    {
        'id': 'artifact:crimsonwitchofflames.expiry',
        'name': '叠层结束',
        'phase': 'expiry',
        'condition': '十秒内没有再次叠层',
        'effect': '清除全部层数',
        'implementation': 'gi_simulator.equipment.artifacts.crimson_witch.mechanics:expire_crimson_witch',
    },
)
