"""渡过烈火的贤人：身份、件数规则与机制索引。"""
SOURCE = 'artifact:lavawalker'
KEY = 'lavawalker'
IDENTITY = 14003

EFFECT_2PC = "火元素抗性提高40%。"
EFFECT_4PC = "对处于火元素影响下的敌人造成的伤害提升35%。"

PYRO_RES = 40
PYRO_DAMAGE_BONUS = 35

ARTIFACT_RULES = {
    'automatic': (),
    'manual': (
        {
            'pieces': 2,
            'stats': {},
            'damage_types': [],
            'condition': '火元素抗性提高 40%；只作用于装备者受到的火元素伤害（incoming_damage 按 incoming_element 换算，gcsim 未实现）。',
        },
        {
            'pieces': 4,
            'stats': {'damage_bonus': PYRO_DAMAGE_BONUS},
            'damage_types': [],
            'condition': ('本次命中时敌人处于火元素影响下（含燃烧期间仍在的火元素），造成的伤害提升 35%；按 '
                          'HitContext.enemy_auras 判断，按帧战斗按本次命中反应前的敌人状态自动填写（gcsim 同）。'),
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:lavawalker.pyro_resistance',
        'name': '2件套火元素抗性',
        'phase': 'incoming_damage',
        'condition': '至少装备2件，装备者受到火元素伤害',
        'effect': '火元素抗性提高40%（自身基础抗性按 0%，与其他抗性提升相加后按抗性乘区换算）',
        'implementation': 'gi_simulator.equipment.artifacts.lavawalker.mechanics:pyro_resistance',
    },
    {
        'id': 'artifact:lavawalker.pyro_damage',
        'name': '4件套火元素影响增伤',
        'phase': 'hit',
        'condition': '至少装备4件，本次命中时敌人处于火元素影响下',
        'effect': '造成的伤害提升35%',
        'implementation': 'gi_simulator.equipment.artifacts.lavawalker.mechanics:hit_damage_bonus',
    },
)
