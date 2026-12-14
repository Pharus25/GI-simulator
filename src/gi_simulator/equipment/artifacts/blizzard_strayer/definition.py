"""冰风迷途的勇士：身份、件数规则与机制索引。"""
SOURCE = 'artifact:blizzardstrayer'
KEY = 'blizzardstrayer'
IDENTITY = 14001

EFFECT_2PC = "获得15%冰元素伤害加成。"
EFFECT_4PC = "攻击处于冰元素影响下的敌人时，暴击率提高20%；若敌人处于冻结状态下，则暴击率额外提高20%。"

CRYO_BONUS = 15
CRYO_CRIT_RATE = 20
FROZEN_EXTRA_CRIT_RATE = 20

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'cryo': CRYO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'crit_rate': CRYO_CRIT_RATE + FROZEN_EXTRA_CRIT_RATE},
            'damage_types': [],
            'condition': ('本次命中时敌人处于冰元素影响下（20%）或冻结状态（40%）；按 HitContext.enemy_auras 判断，'
                          '按帧战斗按本次命中反应前的敌人状态自动填写（gcsim 同）。'),
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:blizzardstrayer.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '冰元素伤害加成15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:blizzardstrayer.cryo_crit',
        'name': '4件套冰元素影响暴击',
        'phase': 'hit',
        'condition': '至少装备4件，本次命中时敌人处于冰元素影响下（含冻结）',
        'effect': '暴击率提高20%；敌人冻结时再提高20%',
        'implementation': 'gi_simulator.equipment.artifacts.blizzard_strayer.mechanics:hit_crit_bonus',
    },
)
