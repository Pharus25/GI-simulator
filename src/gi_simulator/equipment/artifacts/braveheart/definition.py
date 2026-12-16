"""勇士之心：身份、件数规则与机制索引。"""
SOURCE = 'artifact:braveheart'
KEY = 'braveheart'
IDENTITY = 10002

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "对生命值高于50%的敌人，造成的伤害增加30%。"

ATTACK_BONUS = 18
DAMAGE_BONUS = 30

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {'damage_bonus': DAMAGE_BONUS}, 'damage_types': [],
         'condition': '对生命值高于 50% 的敌人造成的伤害增加 30%；引擎没有敌人生命值模型，由 BraveheartState.enemy_above_half_hp '
                      '显式开启（默认关闭，gcsim 只在按血量模式下生效）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.braveheart'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力提高18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.enemy_above_half', 'name': '4件套对高生命值敌人增伤', 'phase': 'collect',
     'condition': '至少装备4件，且调用方声明敌人生命值高于50%（enemy_above_half_hp）',
     'effect': '造成的伤害增加30%', 'implementation': f'{_IMPL}.mechanics:collect_passive_buffs'},
)
