"""平息鸣雷的尊者：身份、件数规则与机制索引。"""
SOURCE = 'artifact:thundersoother'
KEY = 'thundersoother'
IDENTITY = 14002

EFFECT_2PC = "雷元素抗性提高40%。"
EFFECT_4PC = "对处于雷元素影响下的敌人造成的伤害提升35%。"

ELECTRO_RES = 40
ELECTRO_DAMAGE_BONUS = 35

ARTIFACT_RULES = {
    'automatic': (),
    'manual': (
        {
            'pieces': 2,
            'stats': {},
            'damage_types': [],
            'condition': '雷元素抗性提高 40%（未模拟角色元素抗性，与 gcsim 一致）。',
        },
        {
            'pieces': 4,
            'stats': {'damage_bonus': ELECTRO_DAMAGE_BONUS},
            'damage_types': [],
            'condition': ('本次命中时敌人处于雷元素影响下，造成的伤害提升 35%；按 HitContext.enemy_auras 判断，'
                          '按帧战斗按本次命中反应前的敌人状态自动填写（gcsim 同）。'),
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:thundersoother.electro_damage',
        'name': '4件套雷元素影响增伤',
        'phase': 'hit',
        'condition': '至少装备4件，本次命中时敌人处于雷元素影响下',
        'effect': '造成的伤害提升35%',
        'implementation': 'gi_simulator.equipment.artifacts.thundersoother.mechanics:hit_damage_bonus',
    },
)
