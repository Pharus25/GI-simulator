"""翠绿之影：身份、件数规则与机制索引。"""
SOURCE = 'artifact:viridescentvenerer'
KEY = 'viridescentvenerer'
IDENTITY = 15002

EFFECT_2PC = "获得15%风元素伤害加成。"
EFFECT_4PC = ("扩散反应造成的伤害提升60%，星扩散反应造成的伤害提升20%。根据扩散的元素类型，降低受到影响的敌人40%的对应元素抗性，"
              "持续10秒。对敌人触发星扩散反应时，也会降低其40%的冰元素抗性。同元素类型的抗性降低效果无法叠加。")

ANEMO_BONUS = 15
SWIRL_BONUS = 60
STELLAR_SWIRL_BONUS = 20
RESISTANCE_SHRED = 40
SHRED_DURATION = 10
SWIRL_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'anemo': ANEMO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'resistance_shred': RESISTANCE_SHRED},
            'damage_types': [],
            'condition': ('扩散/星扩散反应伤害加成由 4 件套反应修正常驻提供；装备者在场时触发扩散（星扩散视为冰）'
                          '后，敌人对应元素抗性降低 40%，持续 10 秒，同元素不叠加（gcsim 要求装备者在场）。'),
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:viridescentvenerer.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '风元素伤害加成15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:viridescentvenerer.swirl_bonus',
        'name': '4件套扩散伤害',
        'phase': 'collect',
        'condition': '至少装备4件，装备者参与的扩散或星扩散伤害',
        'effect': '扩散反应伤害提升60%，星扩散提升20%',
        'implementation': 'gi_simulator.equipment.artifacts.viridescent.mechanics:collect_passive_buffs',
    },
    {
        'id': 'artifact:viridescentvenerer.shred',
        'name': '4件套抗性降低',
        'phase': 'event / on_reaction_damage',
        'condition': '至少装备4件，在场的装备者触发扩散（对应元素）或星扩散（冰），或装备者的扩散伤害命中敌人（如琴的领域扩散角色自身元素，gcsim 同）',
        'effect': '敌人对应元素抗性降低40%，持续10秒；同元素效果不叠加',
        'implementation': 'gi_simulator.equipment.artifacts.viridescent.mechanics:shred_on_swirl',
    },
)
